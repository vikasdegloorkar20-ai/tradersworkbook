# Sprint 1 release plan and QA gate

Prepared by Vikram Nair (CTPO) for TW-027. Rule: nothing reaches the live site untested or unapproved.

## 1. How a change reaches the live site

1. **Proposal.** Write what will change, why, and which pages it touches.
2. **CEO approval** of the proposal.
3. **Build in a copy.** Never edit the live site directly. If a second Supabase project fits the current plan, use it for testing. Check the plan's limits first.
4. **Test.** Siddharth runs the test cases and writes the result on the task.
5. **CEO sign-off** on the test result.
6. **Back up.** Export the data before any change that touches the database.
7. **Release** outside market hours. NSE trading runs 9:15 to 15:30 IST on weekdays, so release after 16:00 or on a weekend.
8. **Check** the live site with the same test cases, in the same hour.
9. **Rollback** if any critical test fails: restore the previous version and the backup, then tell the CEO.

## 2. The QA gate (all must pass)

- [ ] The change matches the approved proposal and nothing else.
- [ ] Tests for the changed pages pass, with results recorded.
- [ ] Calculation tests (P&L, R, drawdown, win rate) still pass.
- [ ] A user cannot see another user's data (security checklist, TW-034).
- [ ] No test posts, test accounts or debug text are left behind.
- [ ] The app works on a phone-sized screen.
- [ ] Wording on the page follows the claims rules (no tips, no predictions).
- [ ] A backup exists and a rollback step is written.

## 3. Bug severity

| Level | Meaning | Response |
|---|---|---|
| Critical | Data loss, data exposed to another user, wrong money figures, login broken | Stop and fix before anything else |
| High | A main feature fails for many users | Fix in the current sprint |
| Medium | A feature fails in a limited case or confuses users | Plan for the next release |
| Low | Wording, spacing, polish | Backlog |

## 4. Sprint 1 scope guard

In scope: the backlog items marked priority 1 and 2 in the audit backlog, and the Import trades specification.
Out of scope this sprint: the TradingView chart (needs a data decision), new Community features, mobile app.

## 5. Open questions

1. Is there a way to run a test copy of the database on the current plan?
2. Who can deploy: the CEO, a freelancer, or someone else? Deploys need a named person.
3. Where is the code stored today?
