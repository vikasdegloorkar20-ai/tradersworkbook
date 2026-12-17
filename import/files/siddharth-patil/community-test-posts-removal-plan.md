# Plan: remove the Community test posts safely

Prepared by Siddharth Patil for TW-030 (audit finding F-01). Draft for CEO approval. **Nothing has been deleted.** Table and column names below are assumed until I see the real ones.

## What we saw

The Community page showed two test posts: one by "admin" (text like "Hello ......post 2" and gibberish) and one by "test" ("Hello....Post 1"). More posts may exist below the visible part of the page.

## Steps

1. **Back up first.** Export the Community posts, comments and likes tables (CSV from the Supabase table view) and save them with today's date.
2. **Look, do not change.** Run a read-only query to list every post with its ID, author, date and the start of its text.
3. **Show the CEO the list.** The CEO marks which IDs are test posts. Only those are removed.
4. **Delete only the approved IDs.** Check whether comments and likes are removed with a post, or whether they must be removed first.
5. **Check the live page** as a normal user and confirm only real content remains (outside market hours).
6. **Prevent it happening again** (below).

## Read-only query (assumed names)

```
select id, author, created_at, left(body, 60) as start
from public.community_posts
order by created_at;
```

## Delete query, to run only after approval

```
delete from public.community_posts where id in (/* approved IDs only */);
```

Prefer hiding over deleting if the table has a "hidden" or "deleted" flag. That is reversible.

## Preventing it

- Do all testing in a separate test project or with clearly named test accounts whose posts are removed after each test.
- Keep the "admin" account for administration only. Do not use it to post.
- Give an admin a way to hide or remove a post from the page without opening the database.

## Needed to run this

1. The real table names and permission to run the queries.
2. The CEO's approval of the exact IDs.
3. A quiet time: outside NSE hours (9:15 to 15:30 IST).
