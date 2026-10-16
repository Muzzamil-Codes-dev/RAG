"""G0.2 absence rule: absence may only be stated through the status.

Single contract: an answer or claim that says something is not stated / not provided / not
specified needs status insufficient_evidence. Comparison: it needs partially_answered (or
insufficient_evidence) with each contract it is about named in missing_information, and an
`answered` comparison must cite every contract. Patterns come from G0.1 Q009, Q015, Q074
and Q144. The rule is off unless absence_rule=True (G0 and G0.1 ran without it).
"""

import pytest

from contract_intel.validation.answer_checks import absence_statements, validate_answer

CLAUSES = {
    "C002:Article5(1)": (
        "unless either Party notifies the other Party of its intention not to renew in writing "
        "at least three calendar months before the expiration of the then current Term."
    ),
    "C006:12.3": "This Agreement shall be construed in accordance with the laws of the "
    "State of New Jersey.",
    "C006:6.2": "Integra shall retain such records and documentation for a period that is "
    "consistent with its Records Retention Policy.",
    "C025:2": "Unless either party gives written notice at least 60 days prior to the end.",
    "C010:4": "Fees do not include applicable taxes. Services not specified in Schedule A are "
    "billed at hourly rates.",
}
SINGLE = ["C006"]
PAIR = ["C002", "C025"]


def claim(text: str, cid: str, quote: str) -> dict[str, object]:
    return {"text": text, "citations": [{"clause_id": cid, "quote": quote}]}


RETENTION = claim(
    "Records are kept per the Records Retention Policy.",
    "C006:6.2",
    "consistent with its Records Retention Policy",
)
NOTICE_C002 = claim(
    "C002 requires notice three calendar months before expiry.",
    "C002:Article5(1)",
    "at least three calendar months before the expiration",
)
NOTICE_C025 = claim("C025 requires 60 days' notice.", "C025:2", "at least 60 days prior")
NJ = claim("C006 is governed by New Jersey law.", "C006:12.3", "laws of the State of New Jersey")


def answer(
    status: str, text: str, claims: list[dict[str, object]], missing: str = ""
) -> dict[str, object]:
    return {"status": status, "answer": text, "claims": claims, "missing_information": missing}


def absence_failures(raw: dict[str, object], contracts: list[str]) -> list[str]:
    fails = validate_answer(raw, CLAUSES, contract_ids=contracts, absence_rule=True)
    return [f for f in fails if f.startswith("absence")]


# Patterns that must fail


def test_q074_not_stated_inside_partially_answered_single_contract_fails() -> None:
    raw = answer(
        "partially_answered",
        "The exact number of years Integra must retain the Net Sales records is not stated; "
        "instead, they are kept for a period consistent with its Records Retention Policy.",
        [RETENTION],
        "Number of years not stated.",
    )
    assert absence_failures(raw, SINGLE)


def test_q144_no_provision_inside_answered_single_contract_fails() -> None:
    raw = answer(
        "answered",
        "The agreement does not provide for termination for convenience during the Term. "
        "There is no provision for termination for convenience during the Term.",
        [NOTICE_C002],
    )
    assert absence_failures(raw, ["C002"])


def test_q009_confident_absence_for_one_side_of_an_answered_comparison_fails() -> None:
    raw = answer(
        "answered",
        "C002 requires notice three calendar months before expiry. C025 does not state any "
        "requirement for notice to prevent renewal.",
        [NOTICE_C002],
    )
    fails = absence_failures(raw, PAIR)
    assert fails and any("C025" in f for f in fails)


def test_q015_not_stated_in_the_evidence_with_status_answered_fails() -> None:
    raw = answer(
        "answered",
        "C006 is governed by New Jersey law. The governing law for C014 is not stated in the "
        "provided evidence.",
        [NJ],
    )
    assert absence_failures(raw, ["C006", "C014"])


def test_comparison_partial_must_name_the_missing_contract_in_missing_information() -> None:
    text = "C006 is governed by New Jersey law. The governing law for C014 is not stated."
    wrong_side = answer("partially_answered", text, [NJ], "C006: nothing missing")
    assert absence_failures(wrong_side, ["C006", "C014"])
    right_side = answer("partially_answered", text, [NJ], "C014: governing law not in evidence")
    assert absence_failures(right_side, ["C006", "C014"]) == []


def test_answered_comparison_must_cite_every_contract() -> None:
    raw = answer("answered", "C002 requires three calendar months' notice.", [NOTICE_C002])
    fails = absence_failures(raw, PAIR)
    assert fails and any("C025" in f for f in fails)


@pytest.mark.parametrize(
    "sentence",
    [
        "The liability cap is not specified.",
        "The agreement is silent on assignment.",
        "The contract does not contain a non-compete.",
        "It does not mention a renewal fee.",
        "The renewal fee is not set out in the agreement.",
        "No information on the cap is provided in the evidence.",
        "The cap is not provided in the excerpts.",
        "The notice period is not addressed in the provided clauses.",
        "There is no express provision on audit rights.",
    ],
)
def test_absence_phrasings_are_detected(sentence: str) -> None:
    assert absence_statements(sentence)


# Answers that must pass


def test_single_contract_gap_moved_to_missing_information_passes() -> None:
    raw = answer(
        "partially_answered",
        "Integra must retain the Net Sales records for a period consistent with its Records "
        "Retention Policy.",
        [RETENTION],
        "The exact number of years is not stated.",
    )
    assert absence_failures(raw, SINGLE) == []


def test_insufficient_evidence_may_say_what_is_missing() -> None:
    raw = answer("insufficient_evidence", "The contract does not state a cap.", [], "No cap.")
    assert absence_failures(raw, SINGLE) == []


def test_complete_answered_comparison_passes() -> None:
    raw = answer(
        "answered",
        "C002 requires three calendar months' notice; C025 requires 60 days.",
        [NOTICE_C002, NOTICE_C025],
    )
    assert absence_failures(raw, PAIR) == []


@pytest.mark.parametrize(
    "sentence",
    [
        "Fees do not include applicable taxes.",
        "Services not specified in Schedule A are billed at hourly rates.",
        "Services not specified in the Statement of Work are billed at hourly rates.",
        "Either party may terminate if the services are not provided on time.",
        "Unless otherwise provided, amendments must be in writing.",
        "The agreement is nonexclusive.",
        "No. The agreement does not establish an exclusive relationship.",
        "The amount of the cap is redacted.",
        "Supplier shall not be required to deliver more than the forecast.",
    ],
)
def test_contract_content_with_negations_is_not_an_absence_statement(sentence: str) -> None:
    assert absence_statements(sentence) == []


def test_rule_is_off_by_default() -> None:
    raw = answer("answered", "The cap is not specified.", [NJ])
    fails = validate_answer(raw, CLAUSES, contract_ids=SINGLE)
    assert not [f for f in fails if f.startswith("absence")]


# Redaction statements are not absence (G0.2a)

Q063_G02 = {  # G0.2 run 1 and 2, first attempt (failed only on its quote, not this check)
    "answer": 'The Datec contact details, including the phone number, are redacted as "[*****]" '
    "in the evidence.",
    "claims": [
        {
            "citations": [{"clause_id": "C019:p0003", "quote": "Datec Contact Details [*****]"}],
            "text": "Datec Contact Details [*****]",
        }
    ],
    "missing_information": "",
    "status": "answered",
}


def test_q063_redaction_statement_passes_the_absence_check() -> None:
    assert absence_failures(Q063_G02, ["C019"]) == []


@pytest.mark.parametrize(
    "text",
    [
        "The cap is not disclosed in the agreement; it is redacted as [***].",
        "The number of days is not stated in the agreement because it is blacked out ([*]).",
        "The amount is not provided in the contract: it appears as $[***].",
        "The fee is not specified; the figure is redacted.",
    ],
)
def test_a_cited_redaction_statement_with_status_answered_passes(text: str) -> None:
    redacted = claim("The amount is redacted.", "C006:6.2", "consistent with its Records")
    assert absence_failures(answer("answered", text, [redacted]), SINGLE) == []


def test_redaction_exemption_needs_a_citation() -> None:
    raw = answer("answered", "The cap is not disclosed in the agreement; it is redacted.", [])
    assert absence_failures(raw, SINGLE)


def test_redaction_in_one_sentence_does_not_excuse_absence_in_another() -> None:
    raw = answer(
        "answered",
        "The cap amount is redacted ([***]). The agreement does not state the currency.",
        [NJ],
    )
    assert absence_failures(raw, SINGLE)


@pytest.mark.parametrize("contracts", [["C002"], PAIR])
def test_absence_patterns_still_fail_after_the_redaction_exemption(contracts: list[str]) -> None:
    raw = answer(
        "answered",
        "There is no provision for termination for convenience. C025 does not state any "
        "requirement for notice.",
        [NOTICE_C002],
    )
    assert absence_failures(raw, contracts)
