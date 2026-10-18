# Contract register v1 (dev contracts only)

17 Oct 2026. Config `experiments/configs/register_v1.yaml`, run `evaluation/results/register_dev_v1`
(git c8212c6, clean tree), stored in `data/contract_intel.sqlite`, table `contract_register`.
The hold-out register is not built.

## Method

- **Extractor:** `gpt-4.1-2025-04-14` (the generator model), temperature 0, seed 20261017,
  strict JSON schema, prompt `src/contract_intel/ingestion/prompts/register_v1.md`.
- **Input:** the whole parsed contract (parser 2.1.0), every clause node with its ID,
  heading path and page.
- **Output per field:**
  - value, or "unknown". "none" is also allowed for renewal_type, termination_notice and
    liability_cap, meaning the full contract has no such term.
  - basis: stated, derived or unknown.
  - source clause_id.
  - a verbatim quote.
- **Validation** (`contract_intel.ingestion.register.validate_field`):
  - the quote must be a normalised substring of the cited clause (with its sub-clauses),
    the same check that answer citations pass;
  - numbers in a stated value must appear in the quote;
  - renewal_type must be one of five values;
  - unknown and none must not cite anything.
- **Retry and fallback:** one retry with the failures. A field that still fails is stored
  as unknown, with the failure recorded in `validation`.
- **Code and tests:** `src/contract_intel/ingestion/register.py`, `scripts/build_register.py`,
  and 16 unit tests in `tests/unit/test_register.py`.

**Discarded run.** A first run was discarded because the tree was dirty (an uncommitted
CLAUDE.md edit) and CLAUDE.md requires clean-tree runs. The run kept here was made from a
clean checkout of the same commit.

## Results

- **Rows:** 20 contracts, 140 rows. Stated 110, derived 25, unknown 5. 15 values are "none".
- **Retries:** 8 contracts needed one retry. 2 fields fell back to unknown after failing
  validation.
- **Cost:** $0.97 (425,530 input / 15,423 output tokens), 133 s.

| Field | Stated | Derived | Unknown | of which "none" |
|---|---|---|---|---|
| counterparty | 19 | 0 | 1 | 0 |
| effective_date | 18 | 2 | 0 | 0 |
| expiry | 11 | 7 | 2 | 0 |
| renewal_type | 16 | 4 | 0 | 3 |
| termination_notice | 16 | 4 | 0 | 4 |
| liability_cap | 12 | 8 | 0 | 8 |
| governing_law | 18 | 0 | 2 | 0 |

Renewal types: automatic 10, by mutual agreement 4, at a party's option 3, none 3.

**Unknowns.**

- **C005 governing_law, C009 governing_law, C020 expiry:** the model returned unknown.
- **C008 counterparty:** validation fallback. The quote joined two table rows with "...".
- **C017 expiry:** validation fallback. It cited a clause ID that does not exist (C017:1.2(X)).

## Known gaps before the spot check

- **Quote coverage.** The quote only has to be a real substring of the cited clause; nothing
  checks that it supports the whole value. For example, C002's counterparty value names both
  parties, but its quote covers only CREMER OLEO.
- **"none" is the model's judgement over the full parsed text.** It is not checked
  deterministically. The spot check and the portfolio drafts are the check.
- **Counterparty** records both contracting parties as named. CLAUDE.md does not define an
  "our side", so it is not a single counterparty.

## Spot check

`reports/register_spotcheck.csv` holds 10 rows sampled uniformly from all 140 (seed
20261017), including unknowns. Each row has contract, field, value, basis, clause_id, quote
and page, plus empty `human_check` and `human_notes` columns for checking against the PDFs.

**Result (Ras, 18 Oct 2026): 10/10 correct.** The C005 governing_law row is "unknown", and the PDF gives no governing law, so unknown is correct.

## Portfolio question drafts

`evaluation/gold/drafts/portfolio_dev_drafts.json` holds 3 drafts (PD1 governing law, PD2
renewal type, PD3 liability cap), tagged `agent_drafted`. They were written by an isolated
subagent that was told not to read the register outputs, the register code, the SQLite
file, the gold questions or the hold-outs. Gold answers come from the PDF text, with a per-contract table of all 20 dev contracts
(value, page, verbatim quote, clause number) and an `uncertain` list. They are not added to
`evaluation/gold/questions.csv` and await Ras's approval.

**Decisions (Ras, 18 Oct 2026), recorded in each draft's `decisions` field:**

| Draft | Contract | Question | Decision |
|---|---|---|---|
| PD2 | C008 | renews automatically? | yes |
| PD3 | C002 | monetary cap? | no (added to the no-cap list) |
| PD3 | C018 | direct damages capped? | yes (stays out of the no-cap list; the text caps indirect and consequential damages at $5,000,000 and delay liquidated damages at 5%) |
| PD1 | C009 | governing law stated? | no |

Still open in the drafts: C023's "laws of the Arizona" wording (PD1), and notes on C010, C013 and C018 renewal wording (PD2) and on C012's split cap quote (PD3). The register has not been
compared with the drafts.
