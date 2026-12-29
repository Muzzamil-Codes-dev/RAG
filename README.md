# Contract Intelligence RAG

I built this to answer questions about contracts and show the exact clause behind each answer. If the contract doesn't say, it tells you there isn't enough evidence and shows the closest clauses.

You can ask about one contract, compare two, or ask across all of them ("which contracts renew automatically?"). It runs on 25 real supply, maintenance, service and outsourcing agreements from CUAD, a public contract dataset. You can also upload your own PDF, or turn any PDF into a short Word summary.

Here is a real answer from my development set, graded correct (Q138, contract C009):

> **Q:** How much notice does a party need to give to stop the XIMAGE maintenance agreement from auto-renewing?
>
> **A:** A party must give at least sixty (60) days prior written notice to stop the XIMAGE maintenance agreement from auto-renewing.
>
> **Citation:** `C009:2` (2. TERM OF AGREEMENT): "either party gives at least sixty (60) days prior written notice of the non-renewal of this Agreement"

## How it works

```mermaid
flowchart LR
    A[Question] --> B{Contracts selected?}
    B -- "1 or 2" --> C[Find the 5 best<br/>clause units per contract]
    C --> G[First answer<br/>quotes and numbers checked,<br/>one retry]
    G -- answered --> V{Verifier reads<br/>all the evidence}
    V -- accepts --> R[Answer with<br/>clause citations]
    V -- objects --> AG
    G -- no answer --> AG[Research agent<br/>max 6 turns, $0.05]
    AG -- "answer passes the<br/>same checks" --> V2{Verifier again}
    V2 -- accepts --> R
    V2 -- objects --> X[Say there is not<br/>enough evidence]
    AG -- "no answer, or limit reached" --> X
    B -- "none" --> P[Model writes a<br/>query plan]
    P -- fits --> S[SQL over a table of<br/>key contract terms]
    S --> R
    P -- "does not fit" --> AG
```

1. **Find the clauses.** I split each contract by its own clause numbering, then combine search by meaning (embeddings) with keyword search (BM25).
2. **Write a first answer.** GPT-4.1 can only cite clauses it was shown. Plain code then checks that every quote is really in the cited clause and that every number in the answer appears in a quote. It gets one retry.
3. **Check it.** A second model call, the verifier, reads all the retrieved clauses, including the ones the answer didn't cite.
4. **Dig further if needed.** If the verifier objects, or there was no answer, a research agent searches again, reads full clauses and follows cross-references. Its answer has to pass the same checks.

The web app shows each step as it happens and highlights the cited words on the contract page. Other programs can use the same contract tools over MCP, a standard way to give tools to AI apps.

## Results

**The agent is promising, but I haven't proven it helps.** On the same 90 development ("dev") questions it scored 81 correct, against 77 without it. It fixed 4 answers and broke none, the same in two runs. But p = 0.125, and I had set the bar at p < 0.05. The score is also optimistic, because I improved the agent after reading its failures on these same questions ([A2 report](reports/A2_summary.md)).

The table shows the system **without the agent**. I kept five contracts aside for the test, froze the test questions, and ran them once, before the agent existed. I won't run them again.

| | Dev (20 contracts) | Test (5 unseen contracts) |
|-|-|-|
| Correct / partial / incorrect | 77 / 5 / 8 of 90 (85.6%) | 45 / 2 / 4 of 51 (88.2%) |
| Right clause in the top 5, within a contract (Recall@5) | 0.926 | 0.935 |
| Citation precision / recall | 0.900 / 0.827 | 1.000 / 0.931 |
| Unanswerable questions it declined | 13 of 13 | 2 of 3 |

The confidence intervals overlap almost completely, so I read this as "it held up on unseen contracts", not "it does better on them". The [final test report](reports/FINAL_test_results.md) has the intervals, costs and every wrong test answer.

**Who did the grading?** A separate model, GPT-5.5, did, and I checked it by hand. We agreed on 30 of 30 random questions. On 17 more, mostly picked because they were hard, my blind grades matched only 0.53 of the time (kappa 0.23, which is weak agreement). So take the borderline grades with caution ([grading notes](reports/G0_summary.md)).

**Speed.** You can read an answer after a median of 1.6 s instead of 2.9 s, because the app shows the first answer while the verifier is still checking it. The final answer takes as long as before. I timed 8 questions ([speed report](reports/speed_summary.md)).

**Repeats.** If I ask the same question about the same contract again, I get the saved answer straight away and it costs nothing. Only settled results are saved. A change to the code, prompts, models or contract text means it is answered anew, and "Check again" asks from scratch.

## PDF to Word summary

The Summarise page turns any PDF with selectable text into a one or two page Word file: key facts, main points, things to watch, and what the document leaves unclear. It doesn't have to be a contract.

It is one model call that reads the whole document, not an agent, because a summary needs all the text and has nothing to search for. The model must give a quote for every point. Code then finds that quote in the PDF, takes the page number from where it is, and checks the numbers. A point that fails is left out, and the file says how many were.

You see the cost before you pay. In my six trial runs on four documents (4 to 60 pages) it cost 2 to 5 cents, took 7 to 9 seconds, and the estimate was within 20% of the real cost. I haven't scored the quality of the summaries. The checks show that a quote is real, not that the summary picked the right points.

## Health page and release check

The Health page shows what happened to the questions people asked: how many were answered, declined or failed, how long they took and what they cost. It keeps one row of numbers per question in `data/usage.sqlite`, and never the question, the contract or the answer.

Below that it says whether a new version is ready. `scripts/release_check.py` compares two saved dev runs on correct answers, refusals, cost and time, against [limits](metrics/release_limits.json) I set before comparing any runs. A missing measurement never counts as a pass.

**My own agent version does not pass.** It gets 4 more answers right and refuses fewer questions wrongly, but it costs 2.35 times as much per question ($0.0145 against $0.0062) and my limit is 2 times. Its time was never recorded for all 90 questions, so that check is open too. The app still uses the agent. I kept the limit where it was, because moving it after seeing the result would make the check worthless. To pass, the agent has to get cheaper and be timed on the full set.

## Decisions, and where I changed my mind

I changed one thing at a time and compared the results question by question. If a change didn't clearly help, I left it out.

- **I split contracts by clause.** Fixed 500-token chunks found the right clause in the top 5 for 0.747 of cases. Splitting by clause took that to 0.926, the biggest search gain in the project ([R1 report](reports/R1_summary.md)).
- **I dropped the reranker,** a second model that re-sorts search results. It fixed too few questions to rule out chance (p = 0.625), lost one question about a blacked-out value, and added 11 to 16 s per query on my CPU ([R4 report](reports/R4_summary.md)).
- **I kept combined search under a rule I refined afterwards.** It didn't clearly help within one contract, but it did across all of them (net 8 more questions, p = 0.021). I decided that should count after seeing the results, so I recorded it as a post-hoc change.
- **I replaced my first AI judge.** It saw only the cited clauses, so it couldn't notice that a neighbouring clause answered better. It failed the bar I had set. The verifier sees all the evidence instead.
- **I use the agent only when it's needed.** 77 of 90 first answers were already correct. Sending every question through an agent would add cost, delay and new ways to be wrong.
- **I made the agent finish.** At first it ran into its limit on 17 of 19 questions. Now its last turn only lets it submit a conclusion, and it reaches a decision on 18 of 19.
- **I removed LangGraph.** It was running three fixed routes. Plain functions do the same job, and replaying 90 stored outputs gave identical answers.
- **I put the limits in code.** The tools refuse any contract you didn't select, whatever the prompt or the contract says. Spending limits work the same way.

The [project walkthrough](docs/PROJECT_WALKTHROUGH.md) covers the rest, including the experiments I dropped.

## What is still weak

- **The verifier is too lenient.** It catches only 1 of 8 flawed first answers. "Still checking" in the app doesn't mean a mistake will be caught.
- **An answer can be well quoted and still wrong.** The worst failures cite a real clause that isn't the one that answers the question. Every code check passes.
- **It misses clauses.** On the test, 3 answerable questions got "not enough evidence" because the right clause ranked 8th or 9th and the model only sees the top 5.
- **Questions across all contracts are barely tested.** I have 3 in dev and 1 in test, and the system without the agent refused the test one. The newer query plans can express that kind of question, but I designed them after seeing a similar one fail, so that isn't evidence that they generalise.
- **The data is small.** It's 25 contracts, and only 3 unanswerable questions in the test. AI agents drafted some of the questions from the PDFs, and I reviewed them before adding them.
- **It hasn't been on the public internet.** It has accounts and passes my own attack tests, but nobody outside has tested it. What I know is missing is in [SECURITY.md](docs/SECURITY.md).
- **Uploads are less certain.** Scanned PDFs don't work, and I haven't measured accuracy on uploaded contracts.

Next, I'd test a stricter verifier on stored answers against a bar set in advance, then write new dev questions, because the current ones shaped the agent. The full list of known problems is in [LIMITATIONS.md](docs/LIMITATIONS.md).

## Run it

You need Python 3.12 or 3.13, [uv](https://docs.astral.sh/uv/) and Node 22 or later. You need an OpenAI key to ask questions, but not to browse contracts.

Prepare the data once. It's built from public CUAD and isn't in git:

```bash
uv sync
bash scripts/fetch_cuad.sh
uv run python scripts/copy_contracts.py
uv run python scripts/ingest.py --set main
uv run python scripts/restore_register.py
```

Put `OPENAI_API_KEY=...` in `.env` (gitignored), then start the app on http://localhost:8000:

```bash
bash scripts/run_demo.sh
```

**Your first account.** Choose "Create an account". Without a mail server, the letter with your code is written to a file in `data/outbox`. To see the Health page, make yourself an admin:

```bash
uv run python -m contract_intel.accounts.admin promote you@example.com
```

Uploads can be up to 20 MB and 200 pages, with selectable text. Only the person who uploaded one can see it. They stay in `data/uploads`, but clauses are sent to OpenAI when you ask about them. A PDF you summarise is sent to OpenAI in full and isn't kept. Saved answers stay on your machine in `data/answer_cache.sqlite`.

**API.** Every call needs a session. The admin command prints one for an account, and it works like a password, so keep it out of files and chats. Add `"mode": "baseline"` to get the first answer only.

```bash
export CONTRACT_SESSION=$(uv run python -m contract_intel.accounts.admin token you@example.com)
curl -s localhost:8000/ask -b "session=$CONTRACT_SESSION" -H "Content-Type: application/json" -d '{"question": "How is the liability limit measured in C014 versus C017?", "contract_ids": ["C014", "C017"]}'
```

**MCP.** This gives the contract tools to Claude Desktop, an IDE or another agent. No API key needed:

```bash
uv run python -m contract_intel.mcp_server
# from a client that starts it in another folder:
uv --directory /path/to/this/repo run python -m contract_intel.mcp_server
```

**Score the agent** on the dev questions. This costs money, resumes where it stopped, and stops before the spending limit. Run one paid process at a time, because they don't share the limit safely:

```bash
uv run python scripts/agent_eval.py
```

**Compare two saved dev runs.** Free, and it exits 0 for ship, 1 for don't ship, 2 for not enough data:

```bash
uv run python scripts/release_check.py G0.2_dev A2_dev
```

**Time the answers** with the app running and `CONTRACT_SESSION` set as above. It costs about $0.01 a question:

```bash
uv run python scripts/time_answers.py --only Q031,Q136
```

**Tests.** No network and no key needed:

```bash
uv run pytest
cd web && npm test
```

**Docker.** `docker compose up -d` serves the same app, with `data/` and the Hugging Face cache mounted. CI builds the image and checks that it starts. I haven't run it with the real data mounted yet.

## Signing in, and what protects the app

You sign up with an email and a password, pass a Cloudflare Turnstile check, and type a six-digit code from your email. Signing in asks for a code too.

- **Every page is closed unless it's on a short public list.** One test asks every route for an answer without a session and expects a refusal.
- **Passwords are stored with scrypt.** Codes and sessions are stored only as hashes, and a code stops working after 5 wrong tries or 10 minutes.
- **An upload belongs to one person.** For anyone else, admins too, it doesn't exist.
- **There are daily limits per person,** because every question costs money.

A public address needs HTTPS, your own Turnstile keys and a mail server. The server refuses to start without them. The settings are in [.env.example](.env.example), and the reasons and known gaps are in [SECURITY.md](docs/SECURITY.md).

## Moving it to AWS

I haven't deployed this. My plan is Bedrock for the model (re-evaluated on dev first), OpenSearch or Postgres for search, RDS Postgres for the contract terms, S3 for the PDFs, and the same container on ECS Fargate. Keys would go in Secrets Manager and logs in CloudWatch.

## Where things are

- `src/contract_intel/` is the system, and `web/` is the React app.
- `evaluation/` has the questions and every run's output. `experiments/configs/` has one config per experiment.
- `reports/` has the written results.

The contracts come from CUAD v1 (The Atticus Project), licensed CC BY 4.0. See [`NOTICE`](NOTICE).
