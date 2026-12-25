# Health page and release check: design and plan

**Goal:** show how the live app is doing, and decide from saved evaluation runs whether a new version may ship.

**Why:** the repo measures retrieval in CI, but nothing shows live use, and nothing checks answer quality, cost and speed together before a release.

**Not changed:** models, prompts, retrieval, verifier and agent. No paid calls. No test split and no hold-out contracts: the check accepts dev runs only. `final_v1` must never be opened.

## Approaches considered

1. **A small SQLite table plus a pure comparison function (chosen).** Works offline and is easy to test.
2. Prometheus and Grafana. The usual choice at scale, but two more services for a single local app.
3. Read the log lines back. Logs go to stderr and are not kept, so there would be nothing to read.

## Live use

`data/usage.sqlite`, one row for each question: time, outcome, path, saved answer or not, latency, cost, tokens, error type. Never the question, contract ids, clause text or answer. A failure to record must never fail an answer. Requests refused by validation (422) or because the service is not loaded (503) are not questions; an error while answering is recorded as failed.

```
GET /usage?days=7   (1 to 90)
{ days, total,
  outcomes: { answered, partially_answered, declined, failed },
  saved: int,
  latency_ms: { median: num|null, p95: num|null, measured: int },
  cost_usd: { total: num, per_1000: num|null },
  by_day: [{ date: "YYYY-MM-DD", total, failed }] }   // every day, oldest first, UTC
```

Latency leaves out saved answers. `p95` is null below 20 measured questions, `median` and `per_1000` are null at zero.

## Release check

A pure function compares a baseline and a candidate dev run on the same question ids.

| Check | Limit |
|---|---|
| Correct answers | No more than 1 fewer |
| Wrong refusals (contract had the answer) | No more than 1 more |
| Missed refusals (contract had no answer) | None more |
| Average cost per question | At most 2 times the baseline |
| p95 time | At most 1.5 times the baseline |

Limits live in `metrics/release_limits.json`, are chosen before looking at the outcome, and must not be adjusted to make a run pass. Any failed check means `dont_ship`. Otherwise any missing measurement means `not_enough_data`, never a silent pass. Otherwise `ship`.

```
GET /release-check
{ baseline: "G0.2_dev", candidate: "A2_dev", questions: int,
  verdict: "ship" | "dont_ship" | "not_enough_data",
  checks: [{ name, label, baseline: num|null, candidate: num|null,
             limit: str, unit: "questions"|"usd"|"ms",
             status: "pass"|"fail"|"not_measured", reason: str }] }
```

`uv run python scripts/release_check.py BASELINE CANDIDATE` prints a table and exits 0 ship, 1 don't ship, 2 not enough data, 3 bad input (different questions, not a dev run, missing files). CI runs it on `G0.2_dev` against `G0.2_dev_rerun`, using committed files.

Known in advance: verifier and agent times were not recorded in A2, so the agent's speed cannot be passed from stored data. Report that, and do not estimate it.

## Tasks and owners

**Backend** (`src/`, `tests/`, `scripts/`, `metrics/`, `.github/`), 3 commits at most:
1. Usage store, recording in the ask route, `GET /usage`. Test: privacy (a unique word in the question appears nowhere in the file), failures, saved answers, percentiles, empty database, day boundaries, a locked or broken file.
2. Release check: run loader, pure function, limits, tests for each verdict and bad input.
3. Script, `GET /release-check`, CI step.

**Frontend** (`web/`), 2 commits at most:
4. API types and client, "Health" page at `#/health` with live use and the empty state.
5. The release check on the same page: verdict in plain words, then each check with its reason.

**Lead:** review, README, LIMITATIONS, fixes, 3 commits at most including this file.

## Review focus

- No questions yet: the page explains itself, with no NaN and no zero that looks like a measurement.
- The server started without data still serves both endpoints.
- Two questions finishing at once are both recorded.
- An old A2 row with a missing field gives `not_measured`, not a crash.
- Colour is never the only sign of pass or fail.
