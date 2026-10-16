"""Retrieval evaluation driven by a YAML config.

    uv run python scripts/retrieval_eval.py experiments/configs/R0.yaml
    uv run python scripts/retrieval_eval.py experiments/configs/R0.yaml --dataset silver
    uv run python scripts/retrieval_eval.py experiments/configs/R0.yaml --final   # test split

Two scopes per unit: within the selected contract, and corpus-wide over the split's
contracts (dev: the 20 non-hold-outs; test: the 5 hold-outs). Writes
evaluation/results/<run_id>/ with metrics.json, per_question.jsonl, config.resolved.yaml
and run.json (git SHA, config hash, index version, model revision, chunk stats).
The test split runs only with --final, which refuses if the frozen test rows changed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from contract_intel.evaluation.citation import resolvability
from contract_intel.evaluation.freeze import add_final_flag, guard_final
from contract_intel.evaluation.gold import load_gold
from contract_intel.evaluation.retrieval_eval import build_units, evaluate_unit
from contract_intel.evaluation.retrieval_metrics import Retrieved, aggregate
from contract_intel.retrieval.baselines import (
    LangChainEmbeddings,
    recursive_chunks,
    semantic_chunks,
)
from contract_intel.retrieval.bm25 import BM25Index
from contract_intel.retrieval.chunking import Chunk, clause_aware_chunks, fixed_size_chunks
from contract_intel.retrieval.corpus import contract_identity, load_contract, split_contracts
from contract_intel.retrieval.embeddings import (
    CachedEmbedder,
    SentenceTransformerEmbedder,
    over_token_limit,
)
from contract_intel.retrieval.fusion import minmax_fusion, rrf
from contract_intel.retrieval.index import VectorIndex
from contract_intel.retrieval.query import normalise_query
from contract_intel.retrieval.reranker import CrossEncoderReranker, rerank
from contract_intel.retrieval.versioning import index_version

GOLD = Path("evaluation/gold/questions.csv")
SILVER = Path("evaluation/silver/questions.jsonl")
RESULTS = Path("evaluation/results")
CACHE = Path("data/cache/embeddings")
CORPUS_EXCLUDED = ("comparison",)
log = logging.getLogger("retrieval_eval")


def _git_sha() -> dict[str, Any]:
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True
    ).stdout
    return {"git_sha": sha.strip(), "git_dirty": bool(dirty.strip())}


def _questions(dataset: str, split: str) -> list[dict[str, Any]]:
    if dataset == "silver":
        if split != "dev":
            raise SystemExit("the silver set covers dev contracts only")
        lines = SILVER.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]
    return [r for r in load_gold(GOLD) if r["split"] == split]


def metric_names(budget: int) -> list[str]:
    return ["recall@1", "recall@5", "recall@10", "mrr", "full_recall@5", f"recall@{budget}tok"]


def summarise(rows: list[dict[str, Any]], budget: int) -> dict[str, Any]:
    names = metric_names(budget)
    scored = [r for r in rows if r["scored"]]
    out: dict[str, Any] = {"units": len(rows), "scored_units": len(scored)}
    for scope in ("within", "corpus"):
        # Comparison questions name contracts only by ID, so they are served by filtering to
        # the named contracts; they stay in within-contract metrics but not the corpus headline.
        units = [r for r in scored if scope == "within" or r["category"] not in CORPUS_EXCLUDED]
        flat = [{"category": r["category"], **{m: r[scope][m] for m in names}} for r in units]
        out[scope] = aggregate(flat, names)
        trap = [r[scope]["distractor_retrieved@5"] for r in rows if r["distractor_clause_ids"]]
        out[scope]["distractor_retrieved@5"] = {
            "n": len(trap),
            "rate": sum(trap) / len(trap) if trap else None,
        }
    absent = [r for r in rows if r["answer_type"] == "absent"]
    out["absent_top_scores"] = {
        r["unit_id"]: {"within": r["within"]["top_score"], "corpus": r["corpus"]["top_score"]}
        for r in absent
    }
    out["unscored_answered"] = [
        r["unit_id"] for r in rows if r["answer_type"] != "absent" and not r["scored"]
    ]
    out["unmapped_evidence"] = {r["unit_id"]: r["unmapped"] for r in rows if r["unmapped"]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config", type=Path)
    ap.add_argument("--dataset", choices=["gold", "silver"])
    ap.add_argument("--cache-dir", type=Path, default=CACHE)
    ap.add_argument("--run-id")
    add_final_flag(ap)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    dataset = args.dataset or cfg.get("dataset", "gold")
    split = cfg.get("split", "dev")
    guard_final(args.final)
    if args.final:
        if dataset != "gold":
            raise SystemExit("--final evaluates the gold test split only")
        split = "test"
    elif split != "dev":
        raise SystemExit("the test split runs only with --final")
    resolved = {**cfg, "dataset": dataset, "split": split}
    config_hash = hashlib.sha256(
        json.dumps(resolved, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()

    started = time.perf_counter()
    git_state = _git_sha()  # before any output is written
    contract_ids = split_contracts(split)
    corpus = {cid: load_contract(cid) for cid in contract_ids}
    records = _questions(dataset, split)
    used = {c for r in records for c in r["contract_ids"]}
    if not used <= set(contract_ids):
        raise SystemExit(
            f"questions use contracts outside the {split} split: {used - set(contract_ids)}"
        )

    ch, em, ret, met = cfg["chunking"], cfg["embedding"], cfg["retrieval"], cfg["metrics"]
    method = ret["method"]
    if method not in ("dense", "bm25", "hybrid_rrf", "hybrid_minmax"):
        raise SystemExit(f"unknown retrieval method {method!r}")
    normalisation = ret.get("query_normalisation", "none")
    if normalisation not in ("none", "strip_own_identity", "strip_request_identity"):
        raise SystemExit(f"unknown query_normalisation {normalisation!r}")
    model = SentenceTransformerEmbedder(
        em["model"], query_prefix=em["query_prefix"], batch_size=em["batch_size"]
    )
    embedder = CachedEmbedder(model, args.cache_dir)

    def chunk_contract(cid: str) -> list[Chunk]:
        text = corpus[cid].text
        if ch["strategy"] == "fixed":
            return fixed_size_chunks(cid, text, model.tokenizer, ch["size"], ch["overlap"])
        if ch["strategy"] == "clause":
            return clause_aware_chunks(
                cid, text, corpus[cid].clauses, model.tokenizer, ch["max_tokens"], ch["merge_under"]
            )
        if ch["strategy"] == "recursive":
            return recursive_chunks(cid, text, model.tokenizer, ch["size"], ch["overlap"])
        if ch["strategy"] == "semantic":
            return semantic_chunks(cid, text, LangChainEmbeddings(embedder), model.tokenizer)
        raise SystemExit(f"unknown chunking strategy {ch['strategy']!r}")

    chunks = [c for cid in contract_ids for c in chunk_contract(cid)]
    over = over_token_limit(chunks, model.max_tokens)
    index = None
    if method != "bm25":
        index = VectorIndex(chunks, embedder.embed_documents([c.text for c in chunks]))
    bm25 = BM25Index(chunks) if method != "dense" else None
    rr_cfg = ret.get("rerank")
    reranker = None
    if rr_cfg:
        if rr_cfg["within"] not in ("none", "all", "top_n") or rr_cfg["corpus"] not in (
            "none",
            "top_n",
        ):
            raise SystemExit(f"bad rerank config {rr_cfg!r}")
        reranker = CrossEncoderReranker(rr_cfg["model"], batch_size=rr_cfg["batch_size"])
    by_contract: dict[str, list[Chunk]] = {}
    for c in chunks:
        by_contract.setdefault(c.contract_id, []).append(c)
    latency: dict[str, list[float]] = {"within": [], "corpus": []}
    rerank_pairs = {"within": 0, "corpus": 0}
    rerank_truncated = {"within": 0, "corpus": 0}

    def reranked(
        scope: str, query: str, first: list[tuple[Chunk, float]], contract_id: str | None
    ) -> list[tuple[Chunk, float]]:
        """Apply the configured reranking to a first-stage ranking (unchanged if none)."""
        mode = rr_cfg[scope] if rr_cfg else "none"
        if reranker is None or mode == "none":
            return first
        if mode == "all":
            assert contract_id is not None
            head: list[tuple[Chunk, float]] = [(c, 0.0) for c in by_contract[contract_id]]
            tail: list[tuple[Chunk, float]] = []
        else:
            head, tail = first[: rr_cfg["top_n"]], first[rr_cfg["top_n"] :]
        texts = [c.text for c, _ in head]
        rerank_pairs[scope] += len(texts)
        rerank_truncated[scope] += reranker.truncated_pairs(query, texts)
        start = time.perf_counter()
        ordered = rerank(query, head, reranker)
        latency[scope].append((time.perf_counter() - start) * 1000)
        seen = {c.chunk_id for c, _ in ordered}
        return (ordered + [(c, s) for c, s in tail if c.chunk_id not in seen])[: ret["top_k"]]

    log.info("indexed %d chunks from %d contracts (%s)", len(chunks), len(contract_ids), method)
    index_cfg = {"chunking": ch, "embedding": {**em, "revision": model.revision}, "retrieval": ret}
    version = index_version([corpus[c].parsed for c in contract_ids], index_cfg)

    def as_retrieved(hits: list[tuple[Any, float]]) -> list[tuple[Retrieved, float]]:
        return [
            (Retrieved(c.chunk_id, c.contract_id, (c.char_start, c.char_end), c.token_count), s)
            for c, s in hits
        ]

    units = build_units(records, corpus)
    request_ids = {r["question_id"]: list(r["contract_ids"]) for r in records}
    rows = []
    query_cache: dict[str, Any] = {}

    def embed(query: str) -> Any:
        if query not in query_cache:
            query_cache[query] = model.embed_query(query)
        return query_cache[query]

    def retrieve(query: str, k: int, contract_id: str | None) -> list[tuple[Chunk, float]]:
        """Top-k units under the configured method, within one contract or corpus-wide."""
        if method == "dense":
            assert index is not None
            return index.search(embed(query), k, contract_id=contract_id)
        assert bm25 is not None
        if method == "bm25":
            return bm25.search(query, k, contract_id=contract_id)
        assert index is not None
        pool = ret["candidates"]
        dense = index.search(embed(query), pool, contract_id=contract_id)
        sparse = bm25.search(query, pool, contract_id=contract_id)
        by_id = {c.chunk_id: c for c, _ in dense + sparse}
        if method == "hybrid_rrf":
            ids = [[c.chunk_id for c, _ in dense], [c.chunk_id for c, _ in sparse]]
            fused = rrf(ids, k=ret["rrf_k"])
        else:
            weight = ret["dense_weight"]
            fused = minmax_fusion(
                [[(c.chunk_id, sc) for c, sc in dense], [(c.chunk_id, sc) for c, sc in sparse]],
                [weight, 1.0 - weight],
            )
        return [(by_id[cid], score) for cid, score in fused[:k]]

    for unit in units:
        within_query = unit.query
        if normalisation in ("strip_own_identity", "strip_request_identity"):
            titles, names = contract_identity(unit.contract_id)
            named = request_ids[unit.question_id] if normalisation.startswith("strip_req") else []
            within_query = normalise_query(unit.query, unit.contract_id, titles, names, named)
        within = as_retrieved(
            reranked(
                "within",
                within_query,
                retrieve(within_query, ret["top_k"], unit.contract_id),
                unit.contract_id,
            )
        )
        whole = as_retrieved(
            reranked("corpus", unit.query, retrieve(unit.query, ret["top_k"], None), None)
        )
        row = evaluate_unit(unit, within, whole, met["budget_tokens"], met["hit_min_fraction"])
        row["query_normalised"] = within_query != unit.query
        rows.append(row)
        log.info("unit %s within_top=%s", unit.unit_id, row["within"]["ranked"][:1])

    metrics = summarise(rows, met["budget_tokens"])
    span = {c.chunk_id: (c.char_start, c.char_end) for c in chunks}
    for scope in ("within", "corpus"):
        hits = [
            (r["contract_id"], span[item["chunk_id"]])
            for r in rows
            if r["scored"] and (scope == "within" or r["category"] not in CORPUS_EXCLUDED)
            for item in r[scope]["ranked"][:5]
            if item["hits"]
        ]
        by_contract: dict[str, list[tuple[int, int]]] = {}
        for cid, s in hits:
            by_contract.setdefault(cid, []).append(s)
        resolvable = sum(
            (resolvability(spans, corpus[cid].clauses) or 0.0) * len(spans)
            for cid, spans in by_contract.items()
        )
        metrics[scope]["citation_resolvability@5"] = {
            "hits": len(hits),
            "share": resolvable / len(hits) if hits else None,
        }
    metrics["queries_normalised"] = sum(1 for r in rows if r["query_normalised"])
    if reranker is not None:
        metrics["rerank"] = {
            "model": rr_cfg["model"],
            "revision": reranker.revision,
            "within": rr_cfg["within"],
            "corpus": rr_cfg["corpus"],
            "top_n": rr_cfg.get("top_n"),
            "max_tokens": reranker.max_tokens,
            "pairs_scored": rerank_pairs,
            "pairs_truncated": rerank_truncated,
        }
    metrics["chunks"] = {
        "total": len(chunks),
        "over_token_limit": len(over),
        "over_token_limit_ids": over,
        "max_tokens": model.max_tokens,
    }
    run_id = args.run_id or (
        f"{cfg['run_name']}_{dataset}_{split}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    )
    out = RESULTS / run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True), encoding="utf-8"
    )
    with (out / "per_question.jsonl").open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    with (out / "chunks.jsonl").open("w", encoding="utf-8") as fh:
        for c in chunks:
            fh.write(json.dumps(c.model_dump(exclude={"text"}), sort_keys=True) + "\n")
    (out / "config.resolved.yaml").write_text(
        yaml.safe_dump(resolved, sort_keys=True), encoding="utf-8"
    )
    run = {
        "run_id": run_id,
        **git_state,
        "config_hash": config_hash,
        "index_version": version,
        "model": em["model"],
        "model_revision": model.revision,
        "dataset": dataset,
        "split": split,
        "final": args.final,
        "contracts": contract_ids,
        "elapsed_seconds": round(time.perf_counter() - started, 1),
    }
    (out / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    if reranker is not None:  # timings vary run to run, so they live outside metrics.json

        def pct(xs: list[float], q: float) -> float | None:
            return round(float(np.percentile(xs, q)), 1) if xs else None

        (out / "latency.json").write_text(
            json.dumps(
                {
                    scope: {"n": len(xs), "p50_ms": pct(xs, 50), "p95_ms": pct(xs, 95)}
                    for scope, xs in latency.items()
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    o = metrics["within"]["overall"]
    c = metrics["corpus"]["overall"]
    scored = metrics["scored_units"]
    print(f"{run_id}: {scored} scored units, {len(chunks)} chunks ({len(over)} over limit)")
    print(f"  within  R@1 {o['recall@1']:.3f}  R@5 {o['recall@5']:.3f}  MRR {o['mrr']:.3f}")
    res = metrics["within"]["citation_resolvability@5"]["share"]
    print(f"  within  citation resolvability@5 {res if res is None else round(res, 3)}")
    print(f"  corpus  R@5 {c['recall@5']:.3f}  R@10 {c['recall@10']:.3f}")
    print(f"  -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
