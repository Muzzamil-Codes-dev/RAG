"""The request log carries IDs, ranks, scores and categories, never text."""

from contract_intel.api.request_log import failure_category, request_record

QUOTE = "Invoices are payable within thirty (30) days"
STATE = {
    "question": "When is payment due under the agreement?",
    "contract_ids": ["C001"],
    "route": "single",
    "final": {"status": "answered", "answer": "Within 30 days.", "claims": []},
    "evidence": [
        {
            "label": "E1",
            "contract_id": "C001",
            "chunk_id": "C001:clause:0002",
            "rank": 1,
            "score": 0.93,
            "clause_ids": ["C001:5"],
        },
    ],
    "evidence_clause_ids": ["C001:5"],
    "attempts": [
        {
            "failures": [f"quote not in C001:5 (claim 1): '{QUOTE}'"],
            "usage": {"input_tokens": 1000, "output_tokens": 80, "cost_usd": 0.0026},
        },
        {"failures": [], "usage": {"input_tokens": 1100, "output_tokens": 70, "cost_usd": 0.0028}},
    ],
    "retried": True,
    "node_latency_ms": {"route": 0.1, "retrieve": 40.0, "generate_validate": 1500.0},
}


def test_failure_messages_are_reduced_to_their_category() -> None:
    assert failure_category(f"quote not in C001:5 (claim 1): '{QUOTE}'") == (
        "quote not in C001:5 (claim 1)"
    )
    assert failure_category("number not quoted: 45 appears in the answer") == "number not quoted"


def test_record_has_ids_ranks_scores_tokens_and_latency_but_no_text() -> None:
    validation = {
        "outcome": "accepted_after_retry",
        "failures_first_attempt": ["quote not in C001:5 (claim 1)"],
    }
    rec = request_record("r1", STATE, validation, False, 1600.0, {"git_sha": "abc"})
    assert rec["evidence"] == [
        {
            "label": "E1",
            "contract_id": "C001",
            "chunk_id": "C001:clause:0002",
            "rank": 1,
            "score": 0.93,
        }
    ]
    assert rec["tokens_in"] == 2100 and rec["retry_used"] is True and rec["outcome"] == "answered"
    blob = str(rec)
    assert STATE["question"] not in blob and QUOTE not in blob and "Within 30 days" not in blob
