"""Everything the graph needs, loaded once (at server start-up or by an offline runner).

load_services builds the retained G0.2 configuration: the dev corpus on the current parse,
retrieval v1 (R3b) over it, the gpt-4.1 generator with prompt g0_v2 and the absence rule, and
the contract register (split dev). Only the 20 dev contracts are loaded: BM25 statistics are
computed over the loaded corpus, so adding the hold-outs would change dev retrieval (and
would touch hold-out data). The G0.3 entailment judge stays off.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from contract_intel.generation.evidence import Retrieve
from contract_intel.ingestion.version import PARSER_VERSION
from contract_intel.providers.base import LLMProvider
from contract_intel.storage.repository import ContractRepository

G02_CONFIG = Path("experiments/configs/G0.2.yaml")
PORTFOLIO_PROMPT = Path("src/contract_intel/generation/prompts/portfolio_v1.md")
REGISTER_DB = Path("data/contract_intel.sqlite")
CACHE = Path("data/cache/embeddings")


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


def load_services(
    config_path: Path = G02_CONFIG,
    register_db: Path = REGISTER_DB,
    generator: LLMProvider | None = None,
) -> Services:
    from dotenv import load_dotenv

    from contract_intel.providers.factory import provider_from_config
    from contract_intel.retrieval.corpus import load_contract, split_contracts
    from contract_intel.retrieval.system import RetrievalV1
    from contract_intel.retrieval.versioning import index_version

    load_dotenv()
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if cfg.get("validation", {}).get("entailment_judge", {}).get("enabled"):
        raise ValueError("the serving graph runs G0.2; the G0.3 judge must stay disabled")
    rcfg = yaml.safe_load(Path(cfg["retrieval_config"]).read_text(encoding="utf-8"))
    corpus = {cid: load_contract(cid) for cid in split_contracts("dev")}
    retrieval = RetrievalV1(corpus, rcfg, CACHE)
    ch, em, ret = rcfg["chunking"], rcfg["embedding"], rcfg["retrieval"]
    index_cfg = {
        "chunking": ch,
        "embedding": {**em, "revision": retrieval.model_revision},
        "retrieval": ret,
    }
    gen = cfg["generator"]
    conn = sqlite3.connect(register_db, check_same_thread=False)
    register = ContractRepository(conn)
    register.create_schema()
    versions = {
        **git_state(),
        "config": str(config_path),
        "config_hash": config_hash(cfg),
        "index_version": index_version([c.parsed for c in corpus.values()], index_cfg),
        "parser_version": PARSER_VERSION,
        "models": {
            "generator": gen["model"],
            "portfolio_mapper": gen["model"],
            "embedding": em["model"],
            "embedding_revision": retrieval.model_revision,
            "entailment_judge": None,
        },
        "prompts": {"generator": gen["prompt"], "portfolio": str(PORTFOLIO_PROMPT)},
    }
    return Services(
        corpus=corpus,
        retrieve=retrieval.retrieve,
        generator=generator or provider_from_config(gen),
        system_prompt=Path(gen["prompt"]).read_text(encoding="utf-8"),
        register=register,
        portfolio_prompt=PORTFOLIO_PROMPT.read_text(encoding="utf-8"),
        top_units=int(cfg["context"]["top_units"]),
        absence_rule=bool(cfg.get("validation", {}).get("absence_rule", False)),
        max_tokens=int(gen.get("max_tokens", 4000)),
        register_split="dev",
        versions=versions,
        index_info={"loaded": True, "chunks": len(retrieval.chunks), "contracts": len(corpus)},
    )
