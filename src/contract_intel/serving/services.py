"""Everything answering needs, loaded once (at server start-up or by an offline runner).

load_services builds the A2 configuration around the retained G0.2 one: the dev corpus on
the current parse, retrieval v1 (R3b) over it, the gpt-4.1 generator with prompt g0_v2 and
the absence rule, the contract register (split dev), and the verifier and agent. Only the 20
dev contracts are loaded: BM25 statistics are computed over the loaded corpus, so adding the
hold-outs would change dev retrieval (and would touch hold-out data). The G0.3 entailment
judge stays off.
"""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import os
import sqlite3
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from contract_intel.agent.adaptive import AdaptiveAnswerer
from contract_intel.agent.budget import MeteredProvider, Price, SpendLedger
from contract_intel.agent.researcher import PROMPT as AGENT_PROMPT
from contract_intel.agent.researcher import AgentConfig, Researcher
from contract_intel.agent.verifier import PROMPT as VERIFIER_PROMPT
from contract_intel.agent.verifier import Verifier
from contract_intel.documents.library import ContractEntry, ContractLibrary
from contract_intel.generation.evidence import Retrieve
from contract_intel.generation.portfolio_plan import PROMPT as PLAN_PROMPT
from contract_intel.ingestion.version import PARSER_VERSION
from contract_intel.providers.base import LLMProvider
from contract_intel.storage.repository import ContractRepository
from contract_intel.summary.summariser import Summariser

if TYPE_CHECKING:
    from contract_intel.retrieval.corpus import CorpusContract
    from contract_intel.retrieval.system import RetrievalV1

log = logging.getLogger(__name__)
AGENT_CONFIG = Path("experiments/configs/A2.yaml")
G02_CONFIG = Path("experiments/configs/G0.2.yaml")
SUMMARY_CONFIG = Path("experiments/configs/S1.yaml")
PORTFOLIO_PROMPT = Path("src/contract_intel/generation/prompts/portfolio_v1.md")
REGISTER_DB = Path("data/contract_intel.sqlite")
CACHE = Path("data/cache/embeddings")
UPLOADS = Path("data/uploads")


@dataclass
class Services:
    corpus: Mapping[str, Any]
    retrieve: Retrieve
    generator: LLMProvider
    system_prompt: str
    register: ContractRepository
    portfolio_prompt: str
    top_units: int = 5
    absence_rule: bool = True
    max_tokens: int = 4000
    register_split: str = "dev"
    versions: dict[str, Any] = field(default_factory=dict)
    index_info: dict[str, Any] = field(default_factory=dict)
    plan_prompt: str = ""
    adaptive: AdaptiveAnswerer | None = None  # None serves the G0.2 baseline only
    ledger: SpendLedger | None = None
    library: ContractLibrary | None = None
    summariser: Summariser | None = None
    public_contract_ids: frozenset[str] = frozenset()  # traces may leave the machine for these

    @property
    def base_contract_ids(self) -> list[str]:
        """The register's contracts: what a portfolio question ranges over."""
        return sorted(self.public_contract_ids or self.corpus)

    def may_trace(self, contract_ids: Sequence[str]) -> bool:
        return bool(contract_ids) and self.public_contract_ids.issuperset(contract_ids)


def config_hash(cfg: Mapping[str, Any]) -> str:
    """The same hash generation_eval records in run.json."""
    return hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()


def git_state() -> dict[str, Any]:
    """Commit and dirty flag; in the Docker image (no git) the SHA given at build time."""
    try:
        sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            capture_output=True,
            text=True,
        ).stdout
    except FileNotFoundError:
        sha, dirty = "", ""
    if not sha.strip():
        return {"git_sha": os.environ.get("CONTRACT_INTEL_GIT_SHA", "unknown"), "git_dirty": None}
    return {"git_sha": sha.strip(), "git_dirty": bool(dirty.strip())}


def _entries(corpus: Mapping[str, Any], register: ContractRepository) -> dict[str, ContractEntry]:
    """Display details for the fixed corpus, with party names from the register."""
    from contract_intel.retrieval.corpus import MANIFEST, PDF_DIR

    parties = {
        r["contract_id"]: r["value"]
        for r in register.query_register("counterparty", "list", "", "dev")
    }
    with MANIFEST.open(encoding="utf-8") as fh:
        rows = {r["contract_id"]: r for r in csv.DictReader(fh) if r["contract_id"] in corpus}
    return {
        cid: ContractEntry(
            contract_id=cid,
            title=r["title"].title(),
            contract_type=r["contract_type"],
            pdf=PDF_DIR / f"{cid}.pdf",
            pages=corpus[cid].parsed["contract"]["page_count"],
            parties=parties.get(cid, ""),
        )
        for cid, r in rows.items()
    }


def price_of(c: Mapping[str, Any]) -> Price:
    return Price(c["price_in_per_mtok"], c["price_out_per_mtok"], c.get("price_cached_in_per_mtok"))


def open_ledger(cfg: Mapping[str, Any]) -> SpendLedger:
    return SpendLedger(float(cfg["budget"]["limit_usd"]), Path(cfg["budget"]["ledger"]))


def build_adaptive(cfg: Mapping[str, Any], ledger: SpendLedger) -> AdaptiveAnswerer:
    from contract_intel.providers.factory import provider_from_config

    v, a = cfg["verifier"], cfg["agent"]
    judge = MeteredProvider(provider_from_config(v), ledger, price_of(v), "verifier")
    agent = AgentConfig(
        model=a["model"],
        price=price_of(a),
        temperature=a.get("temperature"),
        max_turns=int(a["max_turns"]),
        max_output_tokens=int(a["max_output_tokens"]),
        max_usd=float(a["max_usd_per_question"]),
        conclude=bool(a.get("conclude_on_last_turn", False)),
    )
    return AdaptiveAnswerer(
        Verifier(judge, max_tokens=int(v["max_tokens"])), Researcher(agent, ledger)
    )


def build_summariser(cfg: Mapping[str, Any], ledger: SpendLedger) -> Summariser:
    from contract_intel.providers.factory import provider_from_config

    s = cfg["summariser"]
    provider = MeteredProvider(provider_from_config(s), ledger, price_of(s), "summary")
    return Summariser(
        provider, price_of(s), float(cfg["max_usd_per_document"]), int(s["max_tokens"])
    )


def read_config(path: Path) -> dict[str, Any]:
    cfg: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return cfg


def load_retrieval(rcfg: dict[str, Any]) -> tuple[dict[str, CorpusContract], RetrievalV1]:
    """The dev contracts and the evaluated index over them."""
    from contract_intel.retrieval.corpus import load_contract, split_contracts
    from contract_intel.retrieval.system import RetrievalV1

    corpus = {cid: load_contract(cid) for cid in split_contracts("dev")}
    return corpus, RetrievalV1(corpus, rcfg, CACHE)


def load_corpus_only() -> tuple[Mapping[str, Any], Retrieve, ContractRepository]:
    """The dev corpus, its retriever and the register: no model, no key, no uploads."""
    corpus, retrieval = load_retrieval(
        read_config(Path(read_config(G02_CONFIG)["retrieval_config"]))
    )
    return corpus, retrieval.retrieve, open_register(REGISTER_DB)


def describe_versions(
    config_path: Path,
    adaptive_config: Path | None,
    retrieval: RetrievalV1,
    corpus: Mapping[str, CorpusContract],
) -> dict[str, Any]:
    """What produced an answer: code, configs, prompts, models, index and parser."""
    from contract_intel.retrieval.versioning import index_version

    cfg = read_config(config_path)
    rcfg = read_config(Path(cfg["retrieval_config"]))
    acfg = read_config(adaptive_config) if adaptive_config else None
    revision = retrieval.model_revision
    index_cfg = {
        "chunking": rcfg["chunking"],
        "embedding": {**rcfg["embedding"], "revision": revision},
        "retrieval": rcfg["retrieval"],
    }
    gen = cfg["generator"]
    prompts = {"generator": gen["prompt"], "portfolio": str(PORTFOLIO_PROMPT)}
    if acfg:
        prompts |= {
            "portfolio_plan": PLAN_PROMPT.name,
            "verifier": VERIFIER_PROMPT.name,
            "agent": AGENT_PROMPT.name,
        }
    return {
        **git_state(),
        "config": str(config_path),
        "config_hash": config_hash(cfg),
        "agent_config": str(adaptive_config) if adaptive_config else None,
        "agent_config_hash": config_hash(acfg) if acfg else None,
        "index_version": index_version([c.parsed for c in corpus.values()], index_cfg),
        "parser_version": PARSER_VERSION,
        "models": {
            "generator": gen["model"],
            "portfolio_mapper": gen["model"],
            "embedding": rcfg["embedding"]["model"],
            "embedding_revision": revision,
            "entailment_judge": None,
            "verifier": acfg["verifier"]["model"] if acfg else None,
            "agent": acfg["agent"]["model"] if acfg else None,
        },
        "prompts": prompts,
    }


def open_register(path: Path) -> ContractRepository:
    register = ContractRepository(sqlite3.connect(path, check_same_thread=False))
    register.create_schema()
    return register


def load_services(
    config_path: Path = G02_CONFIG,
    register_db: Path = REGISTER_DB,
    generator: LLMProvider | None = None,
    adaptive_config: Path | None = AGENT_CONFIG,
) -> Services:
    """`generator` replaces the paid model (tests, replay). `adaptive_config=None` turns the
    verifier and the agent off."""
    from dotenv import load_dotenv

    from contract_intel.providers.factory import provider_from_config
    from contract_intel.retrieval.system import RetrievalV1

    load_dotenv()
    cfg = read_config(config_path)
    if cfg.get("validation", {}).get("entailment_judge", {}).get("enabled"):
        raise ValueError("the first answer is G0.2; the G0.3 judge must stay disabled")
    rcfg = read_config(Path(cfg["retrieval_config"]))
    corpus, retrieval = load_retrieval(rcfg)
    gen = cfg["generator"]
    acfg = read_config(adaptive_config) if adaptive_config else None
    ledger = open_ledger(acfg) if acfg else None
    if generator is None:
        generator = provider_from_config(gen)
        if ledger is not None:
            generator = MeteredProvider(generator, ledger, price_of(gen), "generator")
    register = open_register(register_db)
    public = frozenset(corpus)

    def index_upload(contract: CorpusContract) -> Retrieve:
        own = {contract.contract_id: contract}
        return RetrievalV1(own, rcfg, CACHE, model=retrieval.model).retrieve

    versions = describe_versions(config_path, adaptive_config, retrieval, corpus)
    # Uploads join the corpus only after index_version has fingerprinted the evaluated one.
    library = ContractLibrary(
        corpus, retrieval.retrieve, _entries(corpus, register), UPLOADS, index_upload
    )
    for name in library.restore_uploads():
        log.warning("upload %s could not be restored", name)
    return Services(
        corpus=corpus,
        retrieve=library.retrieve,
        generator=generator,
        system_prompt=Path(gen["prompt"]).read_text(encoding="utf-8"),
        register=register,
        portfolio_prompt=PORTFOLIO_PROMPT.read_text(encoding="utf-8"),
        top_units=int(cfg["context"]["top_units"]),
        absence_rule=bool(cfg.get("validation", {}).get("absence_rule", False)),
        max_tokens=int(gen.get("max_tokens", 4000)),
        register_split="dev",
        versions=versions,
        index_info={"loaded": True, "chunks": len(retrieval.chunks), "contracts": len(public)},
        plan_prompt=PLAN_PROMPT.read_text(encoding="utf-8"),
        adaptive=build_adaptive(acfg, ledger) if acfg and ledger else None,
        ledger=ledger,
        library=library,
        summariser=build_summariser(read_config(SUMMARY_CONFIG), ledger) if ledger else None,
        public_contract_ids=public,
    )
