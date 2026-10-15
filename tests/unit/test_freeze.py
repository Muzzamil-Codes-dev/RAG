import re
from pathlib import Path

import pytest

from contract_intel.evaluation.freeze import (
    FrozenTestSplitError,
    canonical_test_rows,
    check_test_freeze,
    guard_final,
    hash_test_rows,
)

HEADER = "question_id,question,split,answer\n"
ROWS = {
    "Q001": "Q001,What term?,dev,Two years.\n",
    "Q002": "Q002,What cap?,test,Fees paid.\n",
    "Q003": "Q003,What law?,test,Delaware.\n",
}


def gold(tmp_path: Path, *rows: str, name: str = "q.csv") -> Path:
    p = tmp_path / name
    p.write_text("﻿" + HEADER + "".join(rows), encoding="utf-8")
    return p


def freeze(tmp_path: Path, *hashes: str) -> Path:
    p = tmp_path / "TEST_FREEZE.md"
    p.write_text("# Freeze\n\n" + "".join(f"sha256: {h}\n" for h in hashes), encoding="utf-8")
    return p


def test_hash_covers_header_and_test_rows_sorted_by_id(tmp_path: Path) -> None:
    p = gold(tmp_path, ROWS["Q003"], ROWS["Q001"], ROWS["Q002"])
    assert canonical_test_rows(p) == (HEADER + ROWS["Q002"] + ROWS["Q003"]).encode()


def test_dev_edits_and_row_order_do_not_change_the_hash(tmp_path: Path) -> None:
    before = hash_test_rows(gold(tmp_path, ROWS["Q001"], ROWS["Q002"], ROWS["Q003"], name="a.csv"))
    dev_edit = ROWS["Q001"].replace("Two", "Three")
    after = hash_test_rows(gold(tmp_path, ROWS["Q003"], dev_edit, ROWS["Q002"], name="b.csv"))
    assert before == after


def test_any_test_row_edit_changes_the_hash(tmp_path: Path) -> None:
    before = hash_test_rows(gold(tmp_path, ROWS["Q002"], ROWS["Q003"], name="a.csv"))
    edited = ROWS["Q003"].replace("Delaware", "Delaware law")
    assert hash_test_rows(gold(tmp_path, ROWS["Q002"], edited, name="b.csv")) != before


def test_check_passes_on_match_and_uses_the_last_recorded_hash(tmp_path: Path) -> None:
    p = gold(tmp_path, *ROWS.values())
    current = hash_test_rows(p)
    assert check_test_freeze(p, freeze(tmp_path, "0" * 64, current)) == current


def test_final_run_refuses_when_test_rows_changed(tmp_path: Path) -> None:
    p = gold(tmp_path, *ROWS.values())
    stale = freeze(tmp_path, "0" * 64)
    with pytest.raises(FrozenTestSplitError, match="dated entry"):
        guard_final(True, p, stale)
    guard_final(False, p, stale)  # dev runs are not gated


def test_freeze_file_without_hash_is_an_error(tmp_path: Path) -> None:
    p = gold(tmp_path, *ROWS.values())
    empty = tmp_path / "TEST_FREEZE.md"
    empty.write_text("# Freeze\n", encoding="utf-8")
    with pytest.raises(FrozenTestSplitError, match="no 'sha256"):
        check_test_freeze(p, empty)


def test_committed_gold_matches_committed_freeze() -> None:
    check_test_freeze()


def test_every_eval_script_guards_final_runs() -> None:
    for script in Path("scripts").glob("*eval*.py"):
        text = script.read_text(encoding="utf-8")
        assert re.search(r"\badd_final_flag\(", text), f"{script} lacks --final"
        assert re.search(r"\bguard_final\(", text), f"{script} does not call guard_final"
