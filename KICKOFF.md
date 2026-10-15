Paste this as your first message in Claude Code, from an empty folder containing CLAUDE.md.

---

Read CLAUDE.md. It holds every design decision for this project; follow it and challenge anything that looks wrong rather than silently changing it.

First task, today, because my gold-set labelling depends on it:

1. Set up the repo skeleton from CLAUDE.md (pyproject with uv or pip, ruff, pytest, a CI workflow running lint and tests, a Dockerfile that builds). Initialise git.
2. Download CUAD (data.zip from github.com/TheAtticusProject/cuad) into data/raw/, outside the package. Confirm which contract-type folders exist and whether any lease category is present.
3. Select 25 contracts following the selection rules in CLAUDE.md. Use CUAD's own annotations (master_clauses.csv or the JSON) to check that the selection covers the 7 register fields, including a few contracts where a field is genuinely absent. Prefer supply, maintenance, service and outsourcing agreements. Flag 5 as parser hold-outs.
4. Write data/manifest.csv with: contract_id (C001...), CUAD filename, contract type, page count, which of the 7 fields CUAD marks as present, redactions yes/no, hold-out yes/no, and a one-line note on formatting quality. Show me the table when done.
5. Copy the 25 PDFs into data/contracts/ named by contract_id so I can open them while labelling.

Stop after step 5 and wait for me. Do not start the parser yet. Commit after each step.
