# Import trades: specification v1

Prepared by Vikram Nair (CTPO) for TW-003. Draft for CEO approval. The feature was called "Add Reports". The audit recommends the name **Import trades**, because "Reports" already means period reports and exports.

## 1. Goal

A member uploads a file from their broker and the journal records their trades from it, so they do not type each trade by hand. There is no broker connection (no API). The member downloads a file from the broker and uploads it.

## 2. In scope and out of scope

| In scope | Out of scope for v1 |
|---|---|
| Upload a broker trade file (CSV or Excel) from the Trade Journal page | Live broker connection |
| Preview before saving | Importing charges, taxes or ledger statements |
| Duplicate detection | Importing from PDF |
| An error report for rows that could not be read | Other asset classes beyond what the first broker file contains |
| The free plan limit: 30 trades in total | Automatic emotion or strategy tags |
| A "tag your imported trades" step after saving | |

## 3. User flow

1. On the Trade Journal page, beside **Add Trade**, the member clicks **Import trades**.
2. They choose their broker from a list, then pick the file. A short note says where to download it from that broker.
3. The portal reads the file and shows a **preview**: how many trades were found, how many are new, how many are duplicates, how many rows cannot be read.
4. The member clicks **Import**. Duplicates are skipped.
5. If the member is on the free plan and has fewer slots than trades, only the trades that fit are imported. The screen says: "12 of 40 imported. Upgrade to import the rest."
6. A result screen offers **Tag your imported trades**: a quick list to add emotion and strategy tags, because imported trades have none (so Psychology and Strategies stay empty otherwise).

## 4. How a file becomes trades

A broker file lists **executions** (each buy or sell), while the journal records **trades** (an entry and an exit). The import must pair them.

- Group executions by instrument, then pair buys and sells in time order (first in, first out) to form trades.
- Partial exits: one entry with two exits becomes one trade with an average exit, or two trades. **Decision needed.**
- Open positions at the end of the file: save as open trades.
- Intraday and delivery trades are both read. F&O contracts keep their full name (underlying, expiry, strike, type).
- Short selling: a sell before a buy is a short trade.
- Times are read in India time.
- The file's columns differ by broker. Each broker gets a small "reader" that maps its columns to the journal's fields.

**The real column names are not known yet.** Ananya's TW-020 needs sample files to confirm them. Nothing in this section should be built until the formats are verified.

## 5. Duplicates

A row is a duplicate if the broker's order and trade identifiers, date and quantity match a trade already imported. If the file has no identifiers, match on instrument, date, time, side, quantity and price. Importing the same file twice must add nothing the second time.

## 6. Errors the member can understand

| Problem | Message |
|---|---|
| Wrong file type | "This looks like a [type] file. Please upload a CSV or Excel file from your broker." |
| Broker not recognised | "We could not match this file to [broker]. Choose the broker you downloaded it from." |
| Row cannot be read | The row appears in a downloadable error list with the reason |
| File too large | Shows the limit |
| Plan limit | Shows how many were imported and how many were not |

## 7. Privacy and security

- Recommendation: process the file and keep **only the parsed trades**, not the original file.
- Check type and size before reading. Never open a file as code.
- A member can import only into their own journal (row-level security).
- Do not log the file's contents.

## 8. Acceptance tests

1. A valid file imports all trades; totals match the broker's own report.
2. Importing it again adds no duplicates.
3. A file with 5 bad rows imports the rest and lists the 5.
4. A free member with 10 slots left and 40 trades imports 10 and sees the upgrade message.
5. Closing the browser mid-import leaves no half-saved trade.
6. An F&O contract keeps its full name.
7. A short trade is recorded as short.
8. The imported trades show on Calendar, Analytics and Reports.

## 9. Open questions

1. **Which broker first?** Sample files are needed.
2. Partial exits: one trade or several?
3. Keep the original file or not? (Recommendation: not.)
4. Do brokerage and charges need to be included? v1 assumes gross.
5. Free limit: lifetime or stored? (Neha's design recommends lifetime.)

## 10. Hand-offs

Neha Joshi: technical design (TW-040) and database design (TW-038). Dev Malhotra: screens (TW-071). Siddharth Patil: tests. Ananya Rao: formats (TW-020).
