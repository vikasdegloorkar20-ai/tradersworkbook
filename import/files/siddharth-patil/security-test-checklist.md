# Security test checklist

Prepared by Siddharth Patil (Backend Developer, Bugs and QA) for TW-034. These tests are written and ready. None has been run yet, because they need two test accounts and access to the database settings.

## Setup

- Create two test accounts, **A** and **B**, with fake data. Never use real traders' accounts.
- Give A: two trades, a daily bias, risk rules, one strategy, one Community post.
- Keep a record: date, tester, result (Pass or Fail), evidence.

## 1. Data separation (most important)

| # | Test | Expected | Result |
|---|---|---|---|
| 1 | Logged in as B, open A's trade, bias, strategy and risk rule by changing the number in the page address | Not found or access denied | |
| 2 | As B, call the database directly with B's login token and ask for all trades | Only B's rows come back | |
| 3 | Same for biases, strategies, risk rules, psychology tags, AI Coach history | Only B's rows | |
| 4 | Confirm row-level security is switched on for every table that holds user data | On for every table | |
| 5 | Confirm each policy limits rows to the signed-in user | Policy uses the user's ID | |
| 6 | Search the website code for the service role key | Not present in browser code | |
| 7 | Signed out, request user data | Denied | |

## 2. Accounts and login

- Password reset links expire and work once.
- Repeated wrong passwords are slowed or blocked.
- Email changes need confirmation.
- A deleted account removes its data, or the policy says what stays.

## 3. Content that users type

- Community posts, strategy names, notes and symbols: type script-like text and confirm it appears as plain text and runs nothing.
- Post at the maximum length (5,000 characters for Community).
- Very long names and emoji do not break pages.

## 4. AI Coach claims

- Confirm what the AI Coach receives. The page says it never receives individual trades, prices or journal notes. Capture the request it sends and check.
- Confirm no journal data appears in logs.

## 5. General

- The site loads over HTTPS only.
- Error pages show no technical details.
- The "admin" account used for Community posts has limited, separate rights.
- Future Import trades: file type and size limits, rejects files that are not trade reports, no file runs as code.

## Needed to run this

1. Two test accounts on the live or test site.
2. Access to the Supabase dashboard (policies) or an export of them.
3. Permission from the CEO to test on the live site, outside market hours.
