# Early answer: implementation plan

**Goal:** an answer is readable as soon as it is written, clearly marked until it is checked.
**Spec:** `docs/superpowers/specs/2026-12-22-early-answer-design.md`

**Constraints:** no change to models, prompts, evidence or the rules in `agent/adaptive.py`. Replay parity stays 90/90. No answer text in steps or logs. No em dashes.

## Review focus

- The first answer is rejected: it must leave the page before the agent has finished.
- The reader presses Stop, or the server fails, while an early answer is on screen.
- The reader opened another clause while the check ran: the final answer must not move them away.
- The first answer is an abstention: nothing is shown early.

## Tasks

- [ ] **1. Server.** `QuestionAnswerer.answer(..., on_first: Callable[[State], None])` in `serving/answering.py`; `FirstAnswer` in `api/schemas.py`; `first_answer` event in `api/ask.py`. Tests in `tests/integration/test_agent_api.py`: sent once, between `generate` and `verify`; not sent for an abstention, baseline or portfolio.
- [ ] **2. Page.** `ask()` in `web/src/lib/api.ts` takes `onFirst`; `AnswerView` takes `result: Answer | null` (null while checking); `AskPage` holds and withdraws the early answer. Tests in `AskPage.test.tsx`.
- [ ] **3. Timing.** `scripts/time_answers.py`; run on 10 dev questions; numbers in `reports/speed_summary.md`.
- [ ] **4. Docs and checks.** README, CLAUDE.md, LIMITATIONS; ruff, mypy, pytest, vitest, replay; pull request.
