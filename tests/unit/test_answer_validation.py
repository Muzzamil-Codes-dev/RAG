from contract_intel.validation.answer_checks import numbers_in, validate_answer

CLAUSES = {
    "C001:5": "5. Payment. Invoices are payable within thirty (30) days of receipt.",
    "C001:9": "9. Law. This Agreement is governed by the laws of Delaware.",
    "C001:11": "11. Cap. Liability shall not exceed [***].",
}


def answer(**kw: object) -> dict[str, object]:
    a: dict[str, object] = {
        "status": "answered",
        "answer": "Invoices are payable within 30 days of receipt.",
        "claims": [
            {
                "text": "Payment is due within thirty days.",
                "citations": [{"clause_id": "C001:5", "quote": "payable within thirty (30) days"}],
            }
        ],
        "missing_information": "",
    }
    a.update(kw)
    return a


def test_valid_answer_passes_every_check() -> None:
    assert validate_answer(answer(), CLAUSES) == []


def test_schema_failure_is_reported_first_and_stops_the_chain() -> None:
    bad = answer(status="probably")
    assert validate_answer(bad, CLAUSES)[0].startswith("schema:")


def test_every_claim_must_cite_something() -> None:
    a = answer(claims=[{"text": "Payment is due within 30 days.", "citations": []}])
    assert any(f.startswith("uncited claim") for f in validate_answer(a, CLAUSES))


def test_quotes_must_be_verbatim_substrings_of_the_cited_clause_after_normalisation() -> None:
    curly = answer(
        claims=[
            {
                "text": "Due in 30 days.",
                "citations": [
                    {"clause_id": "C001:5", "quote": "payable  within thirty (30)\ndays"}
                ],
            }
        ]
    )
    assert validate_answer(curly, CLAUSES) == []
    wrong_clause = answer(
        claims=[
            {
                "text": "Due in 30 days.",
                "citations": [{"clause_id": "C001:9", "quote": "within thirty (30) days"}],
            }
        ]
    )
    assert any(f.startswith("quote not in C001:9") for f in validate_answer(wrong_clause, CLAUSES))


def test_numbers_in_the_answer_must_appear_in_a_cited_quote() -> None:
    a = answer(answer="Invoices are payable within 45 days.")
    assert any("45" in f for f in validate_answer(a, CLAUSES) if f.startswith("number not quoted"))


def test_number_words_and_bracketed_digits_normalise_to_the_same_value() -> None:
    assert numbers_in("thirty (30) days") == {"30"}
    assert numbers_in("twenty-four months and $1,250.50") == {"24", "1250.50"}
    assert numbers_in("12 months") == {"12"}


def test_status_must_match_the_claims() -> None:
    no_claims = answer(claims=[])
    assert any(f.startswith("status") for f in validate_answer(no_claims, CLAUSES))
    abstain_with_claims = answer(status="insufficient_evidence")
    assert any(f.startswith("status") for f in validate_answer(abstain_with_claims, CLAUSES))
    clean_abstain = answer(status="insufficient_evidence", answer="", claims=[])
    assert validate_answer(clean_abstain, CLAUSES) == []


def test_conflicting_evidence_needs_two_different_clauses() -> None:
    one = answer(status="conflicting_evidence")
    assert any(f.startswith("status") for f in validate_answer(one, CLAUSES))
