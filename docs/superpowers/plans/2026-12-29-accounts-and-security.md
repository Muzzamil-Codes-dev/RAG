# Accounts and security: design and plan

**Goal:** RAG can be put on the public internet. Only people with a confirmed email address get in, each person sees only their own uploads, and nobody can run up the model bill.

**Approach:** a small `accounts` package with SQLite, like the usage and cache stores, and one gate in front of every route. The gate is closed by default: a path is private unless it is on a short public list. No new Python dependency.

## Decisions

| Question | Choice | Why |
|---|---|---|
| Passwords | scrypt from the standard library, 12 to 128 characters, common ones refused | Slow to guess, nothing to install |
| Email code | 6 digits, 10 minutes, 5 tries, for sign-up, every sign-in and a password reset | A stolen password alone is not enough |
| Who may use a code | Only the browser that asked for it. It holds a secret ticket | Someone else cannot sign up with your address and have you confirm it |
| Captcha | Cloudflare Turnstile, checked by the server | Free, and it rarely shows a puzzle |
| Sign-in state | Random token in an `HttpOnly`, `SameSite=Strict` cookie. Only its hash is stored | A page script or a copied database cannot use it |
| Roles | `member` and `admin`. An admin sees the health page | Admin is given on the server, never over the web |
| Uploads | Belong to whoever uploaded them. For everyone else the ID does not exist | Admins cannot read them either |
| Answers to strangers | The same whether an address has an account or not | Nobody can find out who is registered |
| Public address without captcha keys, email or HTTPS | The server refuses to start | A forgotten setting must not open the app |

## Limits

- Per address on the network: 20 sign-in, sign-up or reset requests in 15 minutes, and 30 codes.
- Per person: 5 questions a minute, 30 a day, 5 summaries a day, 10 uploads a day.
- A request body: 64 KB, or just over 20 MB for a PDF.

## Tasks

- [ ] 1. `accounts/`: settings, passwords, store, limits, captcha, mail, flows. Tests: `tests/unit/test_accounts.py`
- [ ] 2. `api/gate.py` and `api/auth.py`: gate, routes, headers. Tests: `tests/integration/test_auth_api.py`, with one test that asks every route for an answer without signing in
- [ ] 3. Upload owners, limits on paid routes, health details for admins only
- [ ] 4. Web pages: sign in, sign up, code, reset, account menu
- [ ] 5. One agent attacks it, another writes notes and fixes what matters
- [ ] 6. All checks, answer replay 90/90, README, CLAUDE.md, push

## Most likely to go wrong

- Two requests use the same code at the same moment: one wins.
- The mail server is down: the page still answers, and a new code can be sent.
- The captcha service is down: nobody gets in without it.
- The accounts file cannot be written: private pages answer 503, never open.
- A session ends while the page is open: the page asks to sign in and does not break.
