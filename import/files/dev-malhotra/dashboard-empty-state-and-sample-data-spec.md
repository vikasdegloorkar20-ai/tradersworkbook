# Dashboard empty state and sample-data mode

Prepared by Dev Malhotra (UI/UX Designer) for TW-070. This is a written spec. Mockups follow once the remaining screenshots arrive (TW-067).

## Today

A new user sees "No trades yet" and a Monthly Bias card. The empty card has no button. The Trade Journal's empty state does have one.

## 1. Empty state: three first steps

```
Welcome. Three steps to get started.

[ ] Set your risk rules           [Open Risk Management]
[ ] Add your first trade          [Add trade]
[ ] Write today's bias            [Open Trading Bias]
```

- Each step shows a tick when done.
- The card disappears after all three steps, or when the user closes it.
- Buttons use the same wording as the pages they open.
- Do not pop up a tour. Let the user act.

## 2. Sample-data mode

A button under the steps: "Try with sample data". It exists for new users, demos and marketing screenshots.

Rules:

1. A banner stays at the top of every page: "You are viewing sample data. It is not your trades."
2. About 20 fictional trades, across a few weeks, strategies and emotions, so every page has content.
3. Sample data is never mixed with real trades. Real totals ignore it.
4. A single button, "Remove sample data", clears it.
5. Sample data is not shared to Community and is not sent to AI Coach.
6. When the user adds a real trade, offer: "Remove the sample data now?"

## 3. Where it helps

| Page | Empty state shows | With sample data |
|---|---|---|
| Dashboard | Steps | Performance cards |
| Calendar | Empty month | Coloured days, best and worst day |
| Analytics | "Not enough data" | Time-of-day and R charts |
| Psychology | "Not enough data" | Emotion performance |
| Strategies | "No trades to compare yet" | Strategy comparison |
| AI Coach | "No sessions logged yet" | Example briefing, clearly labelled as sample |

## 4. Wording

- Say "sample data", never "demo trades" or "fake".
- Errors and empty states say what to do next.

## 5. Questions

1. Should the AI Coach show an example briefing in sample mode? It would use fictional numbers, and the wording must stay free of predictions.
2. Should marketing screenshots use sample mode? (Recommended, so no real user data is ever shown.)
