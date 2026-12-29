"""Manage accounts from the server's own command line. There is no web page for this.

uv run python -m contract_intel.accounts.admin promote ada@example.com
"""

from __future__ import annotations

import argparse
import sys

from contract_intel.accounts.settings import clean_email
from contract_intel.accounts.store import AccountStore


def main(argv: list[str] | None = None, store: AccountStore | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["promote", "demote", "disable", "enable", "sign-out", "token"]
    )
    parser.add_argument("email")
    args = parser.parse_args(argv)
    store, email = store or AccountStore(), clean_email(args.email) or ""
    if not store.has_account(email):
        print("No account has that address. Sign up in the app first.", file=sys.stderr)
        return 1
    if args.action in ("promote", "demote"):
        store.set_role(email, "admin" if args.action == "promote" else "member")
    elif args.action in ("disable", "enable"):
        store.set_disabled(email, args.action == "disable")
    elif args.action == "sign-out":
        store.end_all_sessions(email)
    else:  # for scripts such as time_answers.py
        account = store.account_by_email(email)
        if account is None:
            print("That account is disabled.", file=sys.stderr)
            return 1
        print(store.start_session(account.id))
        return 0
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
