# Accessibility review v1: 11 pages (WCAG 2.2)

Prepared by Dev Malhotra (UI/UX Designer) for TW-076, using the WCAG 2.2 accessibility skill. Date: Thursday 3 December 2026. Status: draft for CEO review.

## 1. What this is, and what it is not

This is a review of **screenshots only**: Dashboard, Trade Journal, Calendar, Trading Bias, Analytics, Risk Management, Strategies, Psychology, Reports, AI Coach and Community, in the dark theme. I cannot open the app, run Lighthouse or axe, or test with a keyboard or screen reader. The skill warns that automated tools catch only a subset of problems, and that a score of 100 is not WCAG conformance. So every finding is labelled:

- **[Seen]**: visible in a screenshot.
- **[Needs live audit]**: must be confirmed by someone running the app. Steps are in section 5.

Severity uses the skill's classes: **Critical** (fix immediately), **Serious** (fix before launch), **Moderate** (fix soon).

## 2. What already looks good [Seen]

- Every page has one clear page title (Dashboard, Trade Journal, and so on).
- The left menu has the same order on every page (WCAG 3.2.3).
- Risk Management fields and the Trading Bias note have visible labels.
- Main buttons carry text as well as icons (New Trade, Add Trade, Long, Short).
- Empty states say what to do next.
- The date picker on Trading Bias is a standard date field.

## 3. Findings

| ID | Page | Finding | WCAG | Severity | Status |
|---|---|---|---|---|---|
| A-01 | Community | The post box has only placeholder text ("What did you learn on your trading journey?"). A placeholder is not a label. Add a visible or hidden label. | 3.3.2 | Critical | [Seen] |
| A-02 | All | Keyboard focus is not visible in any screenshot. Every control needs a clear outline (2px, at least 3:1 against the navy background). | 2.4.7, 1.4.11 | Critical if missing | [Needs live audit] |
| A-03 | All | Muted grey text on dark navy (page subtitles, card labels like "STARTING CAPITAL", helper text, footer links) looks low in contrast. Normal text needs 4.5:1. Measure it. | 1.4.3 | Critical if below 4.5:1 | [Needs live audit] |
| A-04 | Header | The theme toggle (sun icon) and the profile circle ("VI") have no visible text. Each needs an accessible name. | 1.1.1, 4.1.2 | Moderate | [Seen] icon-only; [Needs live audit] names |
| A-05 | Header | The red dot on **Add Bias** is the only signal that a bias is not set. Add a text cue and a screen-reader label. It also stays on while you are on the Trading Bias page. | 1.4.1 | Moderate | [Seen] |
| A-06 | Calendar | Days are clickable ("click a day for the detail"). They must be real buttons with names such as "Thursday 19 November, no trades". Today is shown by a blue badge only: add `aria-current="date"` and a text cue. | 2.1.1, 4.1.2, 1.4.1 | Serious | [Seen] badge; [Needs live audit] element type |
| A-07 | Analytics, Psychology, Reports, AI Coach, Trading Bias | The selected tab or choice (period buttons, History Daily or Monthly, AI Coach tabs, Long or Short) is shown by blue fill only. Expose the state (selected or pressed) and support arrow keys on tabs. | 4.1.2, 1.4.1 | Serious | [Seen] colour; [Needs live audit] state |
| A-08 | Footer | The legal links (Terms, Privacy, Refunds, Billing, Disclaimer, Contact) are small and close together. Each target should be at least 24 by 24 pixels. | 2.5.8 | Moderate | [Needs live audit] |
| A-09 | Left menu | 16 items. AI Coach, Community and Settings need scrolling inside the menu. Check the scroll area works by keyboard, focus stays in view, and add a skip link and a labelled navigation landmark. | 2.4.1, 2.4.11 | Serious | [Needs live audit] |
| A-10 | Calendar, Risk | The "N/A" values are coloured green (best day) and red (worst day). When real numbers appear, show a sign (+ or −) and a word, not colour alone. Red and green are hard to tell apart for some users. | 1.4.1 | Moderate | [Seen] |
| A-11 | Risk Management | The message "Enter and stop must differ to compute a size." must be announced to screen readers and linked to the fields. | 3.3.1, 4.1.3 | Moderate | [Seen] text; [Needs live audit] announcement |
| A-12 | Trading Bias, Community, Risk | "Save bias", "Share post" and "Save rules" look dim. If they are disabled, they are exempt from contrast rules but must be marked disabled in the code, not only styled. If they are enabled and look like this, they fail contrast. | 1.4.3, 1.4.11, 4.1.2 | Serious if enabled | [Needs live audit] |
| A-13 | Bias, Community | Character counters (0/1,000 and 0/5,000) should be linked to the text box and announced politely, not on every keystroke. | 4.1.3 | Moderate | [Needs live audit] |
| A-14 | Analytics, Strategies, Psychology | Charts (time of day, R-multiple, strategy comparison, performance by emotion) are empty now. Once there is data, each needs a text alternative or a data table. | 1.1.1 | Serious (when populated) | [Needs live audit] |
| A-15 | All | Check the page language is set (`lang="en"`) and that headings follow a sensible order. | 3.1.1 | Serious if missing | [Needs live audit] |
| A-16 | All | Only the dark theme was seen. The light theme needs the same checks. | 1.4.3 | Moderate | [Needs live audit] |

## 4. Fix first

1. **A-01** (label on the Community post box). Small and clearly a failure.
2. **A-02, A-03, A-12.** Confirm focus outlines, text contrast and button states. These decide whether anything is Critical.
3. **A-04 and A-05** (names for icon buttons, a text cue for the red dot).
4. **A-06, A-07, A-09** (calendar days, selected states, menu).

## 5. How to run the live audit (about 30 minutes)

1. Open the app in Chrome and sign in with a **test account**, not a real user.
2. Press F12, open the **Lighthouse** tab, tick **Accessibility** only, choose **Mobile**, and set the mode to **Snapshot** (so you keep your logged-in state).
3. Click **Analyze** and repeat for each page in the left menu, in dark and light theme.
4. Save each report (three-dot menu, Save as HTML), or screenshot the failed items.
5. Keyboard test: press Tab through each page for two minutes. Can you see where you are? Can you reach everything? Can you leave every box?
6. Zoom the page to 200% and check nothing is cut off.
7. Send the results to me and I will turn them into a fix list with owners.

Lighthouse finds only part of the problems. A score of 100 does not mean the app is accessible.

## 6. Questions for the CEO

1. Can you run the audit in section 5, or should Siddharth Patil include it in his test plan?
2. Is a legal accessibility standard expected for the product (for example because of a partner)? The target would be level AA.
3. Who owns the front-end code today? Fixes A-01, A-04 to A-07 need code changes, which need your approval before anything is released.
