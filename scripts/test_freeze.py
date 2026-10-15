"""Print the test-split hash, or check it against evaluation/gold/TEST_FREEZE.md.

uv run python scripts/test_freeze.py          # print the current hash
uv run python scripts/test_freeze.py --check  # exit 1 if it differs from the freeze
"""

from __future__ import annotations

import argparse
import sys

from contract_intel.evaluation.freeze import FrozenTestSplitError, check_test_freeze, hash_test_rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if not args.check:
        print(hash_test_rows())
        return 0
    try:
        print(f"test split matches freeze: {check_test_freeze()}")
    except FrozenTestSplitError as err:
        print(err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
