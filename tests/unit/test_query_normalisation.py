from contract_intel.retrieval.query import derive_party_names, normalise_query

RARE = {"fonterra", "pnc", "agape", "atp", "midwest", "mmmw", "bny", "fusion", "cpdc"}


def df(token: str) -> float:
    """Document frequency stand-in: listed tokens are rare, everything else common."""
    return 0.001 if token in RARE else 0.2


def test_role_words_are_dropped_and_legal_names_kept_with_their_core() -> None:
    names = derive_party_names(
        [
            '"Buyer" or "PNC"',
            "Premier Nutrition Company, LLC",
            "Customer",
            "Service Provider",
            'each a "Party", collectively "Parties"',
        ],
        df,
    )
    assert "pnc" in names and "buyer" not in names
    assert "premier nutrition company llc" in names and "premier nutrition" in names
    assert "customer" not in names and "service provider" not in names
    assert not any("party" in n for n in names)


def test_prefixes_need_a_rare_token_and_rare_first_words_stand_alone() -> None:
    names = derive_party_names(
        ["AGAPE ATP INTERNATIONAL HOLDING LIMITED", "Bank of South Pacific Ltd"], df
    )
    assert "agape atp" in names and "agape" not in names  # no single-word prefixes
    assert "bank of south pacific" in names  # legal-name core
    assert "bank" not in names and "bank of" not in names  # common words only


def test_parentheticals_are_dropped_from_names() -> None:
    names = derive_party_names(
        [
            "Mellon Investor Services LLC "
            "(operating with the service name BNY Mellon Shareowner Services)"
        ],
        df,
    )
    assert "mellon investor services" in names
    assert not any("operating" in n for n in names)


IDENTITY = {
    "contract_id": "C003",
    "titles": ["MASTER SUPPLY AGREEMENT"],
    "party_names": ["premier nutrition", "pnc", "fonterra"],
}


def test_strips_title_and_parties_and_tidies_the_leftovers() -> None:
    q = (
        "Does the master supply agreement establish an exclusive supply relationship "
        "between PNC and Fonterra?"
    )
    assert normalise_query(q, **IDENTITY) == "Does establish an exclusive supply relationship?"


def test_strips_own_contract_id_but_not_other_ids() -> None:
    q = "Compare the breach-cure periods in C003 and C022."
    assert normalise_query(q, **IDENTITY) == "Compare the breach-cure periods in C022."


def test_query_without_identity_is_unchanged() -> None:
    q = "What notice must the Customer give to cancel?"
    assert normalise_query(q, **IDENTITY) == q


def test_never_returns_an_empty_query() -> None:
    assert normalise_query("PNC?", **IDENTITY) == "PNC?"


def test_matching_ignores_case_punctuation_and_possessives() -> None:
    q = "What is Premier-Nutrition's notice period?"
    assert normalise_query(q, **IDENTITY) == "What is notice period?"


def test_names_inside_a_title_case_defined_term_are_kept() -> None:
    q = "For how long may Fonterra keep selling Treated Fonterra Product from inventory?"
    assert normalise_query(q, **IDENTITY) == (
        "For how long may keep selling Treated Fonterra Product from inventory?"
    )


def test_comparison_queries_also_lose_every_contract_id_named_in_the_request() -> None:
    q = "Compare the breach-cure periods in C003 and C022."
    out = normalise_query(q, **IDENTITY, request_contract_ids=["C003", "C022"])
    assert out == "Compare the breach-cure periods."
