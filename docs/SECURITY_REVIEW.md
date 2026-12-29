# Security review, 29 December 2026

One tester attacked a copy of the app. A second reviewer checked each finding, fixed what was real and wrote this. Both were AI agents, so it does not replace a test by someone outside. The design is in [SECURITY.md](SECURITY.md).

Everything ran on one computer, with a stand-in for the captcha, the mail and the model. No real proxy or mail server was part of it.

## What held

- **The gate.** 11 odd paths and 5 odd methods without a session all gave 401.
- **Codes.** 50 guesses at once on one ticket still counted as 5. One right code used twice at the same moment worked once.
- **Paid limits.** 40 questions at once from one member gave 5 answers and 35 refusals.
- **Uploads.** Another member got 404 or 422 on every route. A saved answer about an upload is behind the same check.
- **Broken input.** Deep nesting, wrong types and strange characters never gave a 500.
- **Load.** 56,727 requests in 20 seconds without a server error. `/health` stayed at 1.9 ms (median).

## What was found and changed

1. **The network address can be forged if the proxy is set up badly (medium).** The tester rotated a made-up address and passed every network limit, 40 out of 40. That test spoke to the app from the proxy's place. A proxy that adds the visitor's address at the end is safe. One that passes the header on unchanged is not, and neither is `FORWARDED_ALLOW_IPS=*`.
   Now an address also gets at most 1,000 password tries a day from all networks together. A public server refuses to start with `*` or a `/0` range. SECURITY.md says what the proxy must do.
2. **A new accounts file could fail when many opened it at once (low).** It failed for 6 of 60 new files with 8 threads, and 7 of 10 with 6 processes. Now the tables are made inside one write lock: 0 of 60 and 0 of 10.
3. **Timing showed who has an account (low).** `/auth/forgot` took 1.07 ms for a known address and 0.66 ms for an unknown or disabled one. Sending a new code had the same leak, also after a sign-up. Now all of them do the same database work and take the same time, to within 0.04 ms.
4. **Signing in again left the old session alive.** Its cookie was gone, so you could not sign it out. It lasted another day, or up to a week if someone had copied it and used it. Now it ends when the new one starts.
5. **A body could arrive forever.** One byte at a time kept a request open without end. Now the whole body has 30 seconds, or 5 minutes for a PDF.
6. **An upload ID could be used again while the server ran,** if someone removed the file by hand. A question in progress could then have read the new owner's text. Now an ID that is still loaded is not given out.

A code review of the whole change came after that, and found more:

7. **Code guesses had no limit per address.** Each new ticket gave 5 more tries, so many networks together could have guessed a reset code in the end. Now an address gets 100 tries a day for each kind of code.
8. **Quotes from contracts reached the server's log.** They were part of the address of a request, and addresses are logged. This was so before there were accounts. Now they are sent in the body.
9. **`APP_URL` had to be typed exactly as a browser writes it.** A capital letter or `:443` would have blocked every form. Now it is put in order at the start.
10. **A reset accepted your own email address as the password.** Now it refuses it, like signing up does.

## What is still open, most important first

1. **Someone with many networks can keep you from signing in.** It takes 1,000 tries a day at your address, and one network can make only 960. A reset opens the address again, but an address gets only 5 letters an hour, and the attacker can ask for those too. Open sessions still work. Resets are easier to block: 100 wrong codes close them for that address for a day, and one network can send those.
   *Next: remember a browser that signed in before, and give it its own limit.*
2. **The proxy set-up is untested.** The app cannot see whether the proxy handles the address header well.
   *Next: before going public, send a forged header through the real proxy and check that the limit still counts.*
3. **A slow visitor can hold connections open.** Headers that never end, or a body after a refusal, are not cut off by the app.
   *Next: set time limits in the proxy, and `--limit-concurrency` in uvicorn.*
4. **A question that is running goes on after you sign out or are disabled.** The stream still gave its answer in both cases. It is only that one request, and it was allowed when it started.
   *Next: check the session again before the answer is sent.*
5. **Saved answers outlive the file.** If you remove an upload, quotes from it stay in `data/answer_cache.sqlite` until newer answers push them out. After a restart its ID can be used again, but the saved answer is found only with exactly the same text.
   *Next: delete an upload's saved answers together with the upload.*
6. **"Saved" tells you that someone asked before.** For a shared contract, anyone who sends the same question sees when it was first answered, but not by whom.
7. **Strangers can fill the tables for a while.** Codes go after 10 minutes and tries after a day, when the next one is written. With 500,000 tries the file was 101 MB and a limit check still took 0.4 ms.
8. **`data/outbox` grows without end.** Only your own machine uses it, because a public server needs a mail server. Its codes stop working after 10 minutes, but the addresses stay. Empty it now and then.
9. **Not tested:** two servers, a real mail server, and the captcha with real keys. I did sign up and sign out in a browser, with Cloudflare's test key.
