# Security

What protects the app, why I chose it, and what is still missing.

## How it works

1. `api/gate.py` sees every request first. It checks the host name, the origin, the size and the session. A path that is not on its public list needs a signed-in person.
2. `api/auth.py` turns the forms into calls to `accounts/access.py`, which holds the rules.
3. `accounts/store.py` keeps accounts, sessions, codes and limits in `data/accounts.sqlite`.

| Danger | What stops it |
| --- | --- |
| Guessing a password | 10 tries in 15 minutes for each address and network, 1,000 a day for each address whatever the network, a captcha, and the code from the email |
| Guessing a code | 5 tries, 10 minutes, a secret ticket that only that browser has, and 100 tries a day for each address over all its tickets |
| A stolen database | scrypt for passwords, hashes for sessions, tickets and codes |
| Finding out who has an account | The same reply and the same database work either way, and letters go out after the reply |
| Another website using your session | A SameSite=Strict cookie, and an origin check on every change |
| A script in the page | A strict content policy, and a cookie that scripts cannot read |
| Reading someone's upload | One rule, `may_see`, on every route that takes a contract ID |
| Running up the bill | Limits per person, on top of the spending limit for the whole app |
| Filling the memory | A size limit before a body is read, a time limit while it is read, and 4 password checks at a time |
| A forgotten setting | A public server does not start without HTTPS, captcha keys and mail, or if it trusts every proxy. It knows that it is public from `APP_URL`, so without that it starts for your own machine and says so in the log |

## What the proxy must do

The limits count visitors by network address. Behind a proxy that address comes from the `X-Forwarded-For` header, so the proxy has to get it right.

- **Set the header, or add the visitor's address at the end of it.** uvicorn reads from the right and takes the first address that is not a trusted proxy, so what a visitor wrote further left is ignored. A proxy that passes the header on unchanged lets a visitor pick any address.
- **`FORWARDED_ALLOW_IPS` names only your own proxies.** With `*`, uvicorn takes the left-most address, which the visitor wrote. The server refuses to start with that. It cannot see the same setting given as a uvicorn option, so do not use `--forwarded-allow-ips`.
- **Nobody reaches the app except through the proxy.**
- **Give up on slow visitors.** The app stops waiting for a slow body, but only the proxy can close a connection that sends its headers one letter at a time.

## Choices I made

- **Sessions in the database, not JWTs.** Signing out has to end a session at once, on every device.
- **1,000 guesses a day for an address, and not fewer.** One network can make 960, so it cannot lock someone out by itself. A reset opens a blocked address again.
- **scrypt, not Argon2.** It is in Python's standard library and OWASP accepts it, so there is no new dependency.
- **A code at every sign-in.** A leaked password alone is not enough.
- **Admins are named on the command line.** No web page can make one, so no bug in a page can either.

## What is still missing

The gaps that an attack test found are in [SECURITY_REVIEW.md](SECURITY_REVIEW.md). These are the ones I chose to live with:

- **One server only.** The limits and accounts are in one SQLite file. Two servers need Postgres.
- **The database is not encrypted.** Email addresses are readable by anyone who can read the file. Use an encrypted disk.
- **No passkeys, and no check against leaked passwords.** I only refuse short and very common ones.
- **You cannot delete your account or an upload yourself.** An admin can disable an account.
- **Email is the weak spot.** Whoever reads your mail can reset your password.
- **Nobody outside has tested this.**
