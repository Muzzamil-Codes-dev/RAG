# Test split freeze

**Rule: test rows may only change with a dated entry in this file explaining why, followed by a new `sha256:` line. The last `sha256:` line is authoritative.**

## Freeze, 15 Oct 2026

- **Frozen rows:** the 52 `split=test` questions in `evaluation/gold/questions.csv`, as committed at `c313dc3` (Add answer_type to gold; freeze gold set at 81 dev / 52 test).
- **Hash method:** SHA-256 over the CSV header plus all test rows, sorted by `question_id` (rows of one question keep their file order). Rows are written with Python `csv.writer` (minimal quoting, `\n` line endings) and encoded as UTF-8 without a BOM. Implementation: `contract_intel.evaluation.freeze`. Dev rows are not hashed. The hash is unaffected by CRLF/LF checkout differences.
- **Check:** `uv run python scripts/test_freeze.py --check`. Every eval script must expose `--final` (`add_final_flag`) and call `guard_final`. A final run refuses to start if the hash differs. `tests/unit/test_freeze.py` checks the committed gold against this file and fails any `scripts/*eval*.py` that lacks the guard.

sha256: 537b3547d398257008a46b430e46fc052bef7be3819b7c48aec153fbe977fd53

### Counts

| category | test |
|-|-|
| exact | 5 |
| paraphrase | 6 |
| numeric | 15 |
| no_answer | 7 |
| multi_clause | 7 |
| clause_number | 5 |
| negation | 3 |
| comparison | 3 |
| portfolio | 1 |
| **total** | **52** |

| answer_type | test |
|-|-|
| answered | 45 |
| redacted | 4 |
| absent | 3 |

All 52 use only the hold-out contracts C007, C011, C015, C022 and C024.

### Known caveats

- **Abstention is indicative only.** Test abstention accuracy rests on 3 `answer_type=absent` questions. Report it with its count and do not draw conclusions from it.
- **Q134 needs a hold-out-only register.** It is the only test portfolio question and must be scored against a register restricted to the five hold-out contracts (docs/LIMITATIONS.md §8, skipped test in `tests/unit/test_portfolio_scope.py`).

## Amendments

### 16 Oct 2026: parser 2.0.0 -> 2.1.0 (no test-row change)

- **What changed:** the clause parser now reads a section number written with a trailing zero
  ("6.0 ANNUAL MAINTENANCE FEES") as top-level section 6 for the numbering chain, keeping the
  written number in the clause ID (`ExhibitA/6.0`). Golden test `tests/unit/test_golden_c014.py`.
- **Developed on dev contracts only:** the defect was found through dev question Q143 (C014
  Exhibit A) and the fix and its golden test use C014, a non-hold-out contract. No hold-out
  parse, hold-out question or hold-out result was inspected while developing or checking it.
- **Hold-outs:** C007, C011, C015, C022 and C024 were re-parsed once with 2.1.0 (authorised by
  Ras), and test gold was re-mapped to clause IDs (`scripts/map_gold.py`). Parse output, mapping
  output and hold-out parse reports were not inspected, and nothing was changed on the basis of
  them. Only the exit status and the recorded parser version were checked.
- **Test rows:** unchanged. The hash below is identical to the freeze; clause IDs are derived
  from the parse at evaluation time and are not part of the hashed rows.

sha256: 537b3547d398257008a46b430e46fc052bef7be3819b7c48aec153fbe977fd53
