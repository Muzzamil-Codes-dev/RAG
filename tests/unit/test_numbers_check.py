"""The numbers-quoted check: clause references and contract IDs are not values, but every
amount, duration, percentage, date or count in the answer must still appear in a quote.

G0 failure that motivated this: clause references ("Clause 6(b)") and contract IDs ("C002"
read as 002) were treated as unquoted numbers, abstaining on 9 correct answers."""

import pytest

from contract_intel.validation.answer_checks import validate_answer

CLAUSES = {
    "C001:6(b)": "(b) Transportation shall be arranged by Flotek.",
    "C001:12.3": "12.3 Either party may terminate on sixty (60) days written notice.",
    "C001:14.2": "14.2 Liability shall not exceed $1,000,000 in aggregate.",
    "C001:7": "7. Delivery. Delivery shall occur on or before July 1, 2001.",
    "C002:Article5(1)": (
        "unless either Party notifies the other Party in writing at least three calendar "
        "months before the expiration of the then current Term"
    ),
    "C025:2": "Unless either party gives written notice at least 60 days prior to the end",
    "C014:ExhibitA/6.0": "YEAR 2 $50,710.00 due in four (4) equal quarterly installments",
}


def answer(text: str, cites: list[tuple[str, str]]) -> dict[str, object]:
    return {
        "status": "answered",
        "answer": text,
        "claims": [{"text": text, "citations": [{"clause_id": c, "quote": q} for c, q in cites]}],
        "missing_information": "",
    }


def number_failures(text: str, cites: list[tuple[str, str]]) -> list[str]:
    fails = validate_answer(answer(text, cites), CLAUSES)
    return [f for f in fails if f.startswith("number not quoted")]


FLOTEK = [("C001:6(b)", "Transportation shall be arranged by Flotek.")]
NOTICE = [("C001:12.3", "terminate on sixty (60) days written notice")]
CAP = [("C001:14.2", "Liability shall not exceed $1,000,000")]
DELIVERY = [("C001:7", "on or before July 1, 2001")]
ARTICLE5 = [("C002:Article5(1)", "three calendar months")]
YEAR2 = [("C014:ExhibitA/6.0", "YEAR 2 $50,710.00")]


@pytest.mark.parametrize(
    ("text", "cites"),
    [
        ("Clause 6(b) says Flotek arranges transportation.", FLOTEK),
        ("Under clause 6(b), Flotek arranges it.", FLOTEK),
        ("Section 12.3 allows termination on 60 days' notice.", NOTICE),
        ("Sections 12.3 and 14.2 apply; notice is 60 days.", NOTICE),
        ("Article IV does not apply; notice is sixty days.", NOTICE),
        ("Article 5(1) requires three calendar months.", ARTICLE5),
        ("Exhibit A 6.0 sets $50,710.00 for Year 2.", YEAR2),
        ("Schedule 1 lists nothing; the cap is $1,000,000.", CAP),
        ("§ 14.2 caps liability at $1,000,000.", CAP),
        ("Clause 14.2 caps liability at $1,000,000.", CAP),
        ("14.2 caps liability at $1,000,000.", CAP),  # bare number of an evidence clause
        ("6.1(b) is not relevant; Flotek arranges transportation.", FLOTEK),  # suffix (b)
        ("Paragraph 3(a)(ii) and sub-clause 4.1 are silent; Flotek arranges it.", FLOTEK),
        (
            "C002 requires three calendar months; C025 requires 60 days.",
            [
                ("C002:Article5(1)", "at least three calendar months before the expiration"),
                ("C025:2", "at least 60 days prior to the end"),
            ],
        ),
        ("In C001, Clause 6(b) makes Flotek responsible.", FLOTEK),
    ],
)  # fmt: skip
def test_clause_references_and_contract_ids_are_not_values(
    text: str, cites: list[tuple[str, str]]
) -> None:
    assert number_failures(text, cites) == []


@pytest.mark.parametrize(
    ("text", "cites", "missing"),
    [
        ("Termination needs 30 days' notice.", NOTICE, "30"),  # quote says sixty (60)
        ("Liability is capped at $5m.", CAP, "5"),  # quote says $1,000,000
        ("Delivery is due by March 31, 2001.", DELIVERY, "31"),  # date not in the quote
        ("Delivery is due by July 1, 2002.", DELIVERY, "2002"),
        ("The rebate is 15% of Net Sales.", CAP, "15"),  # percentage
        ("Year 2 is paid in six instalments of $50,710.00.", YEAR2, "6"),
        ("Under Section 12.3, notice is 45 days.", NOTICE, "45"),  # value next to a reference
        ("Clause 12.3 and 30 days' notice apply.", NOTICE, "30"),  # a duration is not a list item
        ("Liability is capped at 14.2% of fees.", CAP, "14.2"),  # clause number used as a value
        ("The cap is 14.2 million.", CAP, "14.2"),
        ("In C001 the notice period is 90 days.", NOTICE, "90"),  # contract ID removed, value kept
    ],
)  # fmt: skip
def test_unquoted_values_are_still_flagged(
    text: str, cites: list[tuple[str, str]], missing: str
) -> None:
    fails = number_failures(text, cites)
    assert any(f"number not quoted: {missing} " in f for f in fails), fails
