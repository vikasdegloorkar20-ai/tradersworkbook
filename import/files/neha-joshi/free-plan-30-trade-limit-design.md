# Free plan 30-trade limit: server-side design

Prepared by Neha Joshi (Backend Developer, Build) for TW-039. This is a design with a code sketch. Table and column names are assumed until I see the real ones. Test any SQL on a copy first.

## Problem

If the 30-trade limit is checked only on screen, a free user can bypass it by calling the database directly, or with a bulk import. The limit must be enforced in the database.

## Decision needed from the CEO

Your rule: free members can have **30 trades in total**. Two ways to read it:

| Reading | What happens | Risk |
|---|---|---|
| **Stored now:** up to 30 trades in the journal at once | Deleting a trade frees a slot | A user can keep deleting old trades and never pay |
| **Lifetime:** 30 trades ever added | Deleting does not free a slot | Clear and fair, but some users will find it strict |

**Recommendation:** lifetime. Say so plainly on the Membership page.

## Design

1. Keep the user's plan on their profile: free, pro or elite, plus an expiry date for paid plans.
2. Keep a counter on the profile: trades added, never reduced.
3. A database trigger runs before every new trade is saved. If the user is on the free plan and the counter is at 30, the save is refused with a clear error.
4. The page catches that error and shows: "You have used all 30 free trades. Upgrade to add more."
5. Lock the profile row while counting, so two trades added at the same moment cannot both pass.

## Sketch (assumed names)

```
create or replace function public.enforce_trade_limit()
returns trigger language plpgsql security definer set search_path = public as $$
declare p record;
begin
  select plan, trades_added into p from public.profiles where id = new.user_id for update;
  if p.plan = 'free' and p.trades_added >= 30 then
    raise exception 'FREE_LIMIT_REACHED';
  end if;
  update public.profiles set trades_added = trades_added + 1 where id = new.user_id;
  return new;
end $$;
```

Then attach it to the trades table as a before-insert trigger.

## Import trades (bulk)

- Count first: remaining = 30 minus trades added.
- Import up to the remaining number, then show: "12 of 40 trades imported. Upgrade to import the rest."
- Never import half of a single trade. Skip duplicates before counting them.

## Plan changes

- Paying: set the plan, no counter change.
- Plan expires: the user keeps all trades and can view them, but cannot add more until they renew. (A decision for the CEO.)

## Test cases

1. Free user adds trade 30: allowed. Trade 31: refused with the message.
2. Two trades saved at the same moment at trade 29: only one passes.
3. Import of 40 trades with 10 slots left: 10 imported, 30 reported as skipped.
4. Delete a trade at the limit: still refused (lifetime rule).
5. Upgrade to paid: trades can be added again.
6. Direct database call with a free user's login: refused.
