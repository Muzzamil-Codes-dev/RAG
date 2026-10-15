"""F001 Buffalo Wild Wings franchise agreement (CUAD, outside the 25-contract corpus).

Tuning fixture for top-level roman sections (I. - XXVII.) with lettered items inside each
and arabic items that restart under each letter (II.B.1-7, XII.J.1-12). Also: a dot-leader
table of contents on page 1, a letter "I." that follows "H." inside XII, an all-caps
clause (XXIV.A), and Exhibit A, whose numbering inverts (1. then A.).

Expectations were read from the rendered PDF pages, not from parser output.
"""

from tests.unit.golden import clause, parse, squash

CID = "F001"
ROMANS = [
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV",
    "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV", "XXV", "XXVI",
    "XXVII",
]  # fmt: skip


def test_roman_sections_are_top_level_in_order() -> None:
    _, r = parse(CID)
    sections = [c for c in r.clauses if c.clause_id.split(":", 1)[1] in ROMANS]
    assert [c.clause_id.split(":", 1)[1] for c in sections] == ROMANS
    assert all(c.parent_id is None and c.level == 1 for c in sections)
    assert clause(CID, "I").heading == "APPOINTMENT AND FRANCHISE FEE"
    assert clause(CID, "XXVII").heading == "ACKNOWLEDGEMENTS"


def test_section_pages() -> None:
    pages = {k: clause(CID, k).page_start for k in ("I", "II", "III", "IV", "XII", "XXIII", "XXIV")}
    assert pages == {"I": 2, "II": 3, "III": 3, "IV": 4, "XII": 10, "XXIII": 21, "XXIV": 21}


def test_table_of_contents_produces_no_numbered_clauses() -> None:
    _, r = parse(CID)
    assert not [c for c in r.clauses if c.page_start == 1 and c.number in {f"{x}." for x in ROMANS}]


def test_letters_belong_to_their_section() -> None:
    _, r = parse(CID)
    children = lambda key: [  # noqa: E731
        c.clause_id.split(":", 1)[1] for c in r.clauses if c.parent_id == f"{CID}:{key}"
    ]
    assert children("I") == [f"I({x})" for x in "ABCDEFG"]
    assert children("II") == [f"II({x})" for x in "ABCD"]
    assert children("III") == [f"III({x})" for x in "ABCDE"]


def test_arabic_items_restart_under_each_letter() -> None:
    _, r = parse(CID)
    under_iib = [c.clause_id for c in r.clauses if c.parent_id == f"{CID}:II(B)"]
    assert under_iib == [f"{CID}:II(B)({n})" for n in range(1, 8)]
    assert clause(CID, "XII(J)(12)").parent_id == f"{CID}:XII(J)"
    assert clause(CID, "XII(K)").parent_id == f"{CID}:XII"


def test_letter_i_after_h_is_not_a_roman_section() -> None:
    c = clause(CID, "XII(I)")
    assert c.parent_id == f"{CID}:XII"
    assert squash(c.text).startswith("I. All inventory, products and materials")


def test_clause_texts() -> None:
    assert squash(clause(CID, "II(A)").text) == (
        "A. The term of this Agreement is for ten (10) years commencing on the date of this "
        "Agreement, unless terminated as provided by this Agreement."
    )
    assert squash(clause(CID, "II(B)(3)").text) == (
        "3. You have given us written notice of your desire to renew at least six (6) months "
        "but not more than twelve (12) months prior to the end of the term;"
    )
    assert squash(clause(CID, "XXIV(A)").text).startswith(
        "A. THIS AGREEMENT TAKES EFFECT UPON ITS ACCEPTANCE AND EXECUTION BY US, AND SHALL BE "
        "INTERPRETED AND CONSTRUED UNDER THE LAWS OF THE STATE IN WHICH THE FRANCHISED "
        "RESTAURANT IS LOCATED"
    )


def test_exhibit_numbering_inverts() -> None:
    assert clause(CID, "ExhibitA").page_start == 24
    assert clause(CID, "ExhibitA/1").heading == "ACKNOWLEDGMENTS"
    assert clause(CID, "ExhibitA/1(D)").parent_id == f"{CID}:ExhibitA/1"
    assert clause(CID, "ExhibitA/2(A)").parent_id == f"{CID}:ExhibitA/2"
