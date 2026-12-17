# Trader's Workbook: Foundation Pack v1.1

Prepared by Aarav Mehta (Chief of Staff) for TW-015. Replaces version 1.0 of 18 November. Date: Wednesday 25 November 2026.

## 1. Purpose

This pack is the reference for how the AI workforce runs Trader's Workbook. The CEO makes the final decision on everything. Nothing is sent, published, spent, signed or changed on the live site without CEO approval.

## 2. Company profile

| Item | Detail |
|---|---|
| Company | Trader's Workbook: a trading journal and analytics app, in rupees |
| Website | https://tradersworkbook.com/ |
| Stage | No users yet. App version v0.1.0 |
| Legal | Private limited company registration in progress |
| Ownership | The CEO keeps 100%. No equity is given |
| Audience | All Indian stock market traders, including F&O traders (decided 19 Nov) |
| Plans | Pro ₹35 a month, Elite ₹50 a month, Elite yearly ₹510 (about ₹42.50 a month) |
| Free plan | 30 trades in total (rule proposed; lifetime counter recommended) |
| Backend | Supabase, free plan |
| People | No human team at present. The AI workforce is eleven roles |

## 3. Product

Pages seen in the app: Dashboard, Trade Journal, Calendar, Trading Bias, Analytics, Risk Management, Strategies, Psychology, Hall of Fame, Hall of Shame, Reports, Membership, AI Coach (beta), Community and Settings. The footer links Terms and Conditions, Privacy Policy, Refunds and Cancellations, Billing Policy, Disclaimer and Contact Us.

**AI Coach.** According to its page, the journal calculates every number first, the AI only explains them, it never receives individual trades, prices or notes, and it never predicts the market. All wording must match this.

**Planned:** Import trades (broker file upload, previously called Add Reports), psychology tracking system, sample-data mode, TradingView-style chart (on hold until a price data source is chosen).

**Not yet reviewed:** Hall of Fame, Hall of Shame, Membership, Settings and the Add Trade form.

## 4. Business model and partners

- Revenue today: subscriptions only. Nothing earned yet.
- Dhan: proposal on hold at the CEO's request since 19 Nov. No reply from Dhan.
- Partnership principles and the revenue options memo are written. No partner is contacted.

## 5. Organisation

| Department | People |
|---|---|
| CEO Office | Aarav Mehta, Chief of Staff |
| Research | Ananya Rao, Head of Research |
| Product and Technology | Vikram Nair (CTPO), Siddharth Patil (backend, bugs and QA), Neha Joshi (backend, build), Dev Malhotra (UI/UX) |
| Marketing | Meera Kapoor, Chief Marketing Officer |
| Business Development | Rohan Desai, Head of Business Development |
| Operations and Finance | Kavya Iyer, Chief Operating Officer |
| Customer Success | Arjun Sharma (Head), Tara Menon (OD consultant) |

The employees are roles performed by Claude. They do not work between conversations, and they cannot access the live site or database without the CEO providing access.

## 6. How we work

- Working week: Monday to Friday. Saturday and Sunday are holidays.
- **Google Sheet** is the master tracker: Dashboard, Daily Log, Tasks, Team.
- **Local portal** holds the files and the CEO's review. Its CSV export goes into the sheet.
- Every task has an owner, priority, deadline and status. Status words: Not Started, In Progress, Waiting for Information, Waiting for CEO Approval, Blocked, Completed.
- Friday: weekly CEO report from logged work only.
- Releases: proposal, CEO approval, test copy, tests, CEO sign-off, backup, release outside market hours, rollback plan (see the release plan).

## 7. Decisions on record

| Decision | Date |
|---|---|
| Operating structure approved | 19 Nov |
| Dhan proposal on hold | 19 Nov |
| Audience: all Indian stock traders, including F&O | 19 Nov |
| Budget ranges approved as a working estimate | 19 Nov |
| 15-day sprint (23 Nov to 11 Dec) approved | 20 Nov |
| 14 work entries reviewed in the portal (11 approved, 2 pending, 1 with changes requested) | 25 Nov |
| 30-day product priority (D-002) | Open |

## 8. Risks

1. **Code ownership.** The app footer says "Developed by InnovateHive". Get written assignment of the code to the company.
2. **Test posts** are visible in Community.
3. **Claims.** The app and marketing must not read as tips or predictions. See the Indian rules research note.
4. **Data security.** Row-level security has not been tested yet.
5. **Dependence on inputs.** Several tasks wait for screenshots, sample trades, broker files, code or database access.

## 9. Information still missing

1. Registration status of the company.
2. Where the code is stored and who can deploy.
3. AI provider, model and expected calls per user.
4. Instagram handle, support email address and sender name.
5. Sample broker tradebook files.
6. Remaining screenshots: Hall of Fame, Hall of Shame, Membership, Settings, Add Trade form, sign-up and login, mobile view.

## 10. Next review

Sprint review on Friday 11 December. Version 1.2 follows that review.
