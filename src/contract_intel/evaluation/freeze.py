"""Test-split freeze: a SHA-256 over the test rows guards every final evaluation run.

The hash covers the gold CSV header plus every row whose split is "test", sorted by
question_id (rows of one question keep their file order), written with csv.writer
(minimal quoting, "\\n" line endings) and encoded as UTF-8 without a BOM. Dev rows are
not hashed, so dev labelling can continue after the freeze.

evaluation/gold/TEST_FREEZE.md records the frozen hash on a line "sha256: <hex>". A
later dated amendment appends a new line; the last one is authoritative. Eval scripts
take --final through add_final_flag and call guard_final, which refuses to run if the
current test rows no longer match.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
from pathlib import Path

GOLD_FILE = Path("evaluation/gold/questions.csv")
FREEZE_FILE = Path("evaluation/gold/TEST_FREEZE.md")
_HASH_LINE = re.compile(r"^sha256: ([0-9a-f]{64})\s*$", re.MULTILINE)


class FrozenTestSplitError(RuntimeError):
    """The test rows differ from the hash recorded in TEST_FREEZE.md."""


def canonical_test_rows(gold_path: Path = GOLD_FILE) -> bytes:
    with gold_path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        rows = list(reader)
    split, qid = header.index("split"), header.index("question_id")
    test = sorted((r for r in rows if r[split] == "test"), key=lambda r: r[qid])
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows([header, *test])
    return buf.getvalue().encode("utf-8")


def hash_test_rows(gold_path: Path = GOLD_FILE) -> str:
    return hashlib.sha256(canonical_test_rows(gold_path)).hexdigest()


def frozen_hash(freeze_path: Path = FREEZE_FILE) -> str:
    found = _HASH_LINE.findall(freeze_path.read_text(encoding="utf-8"))
    if not found:
        raise FrozenTestSplitError(f"{freeze_path} has no 'sha256: <hex>' line")
    return str(found[-1])


def check_test_freeze(gold_path: Path = GOLD_FILE, freeze_path: Path = FREEZE_FILE) -> str:
    """Return the hash if the test rows match the freeze; raise otherwise."""
    current, frozen = hash_test_rows(gold_path), frozen_hash(freeze_path)
    if current != frozen:
        raise FrozenTestSplitError(
            f"test rows in {gold_path} hash to {current}, but {freeze_path} records {frozen}. "
            "Test rows may only change with a dated entry in TEST_FREEZE.md."
        )
    return current


def add_final_flag(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--final",
        action="store_true",
        help="evaluate the frozen test split; refuses if the test rows changed since the freeze",
    )


def guard_final(final: bool, gold_path: Path = GOLD_FILE, freeze_path: Path = FREEZE_FILE) -> None:
    """Call before any final (test-split) evaluation run."""
    if final:
        check_test_freeze(gold_path, freeze_path)
