# Skill: Developer handoff

Source: written by the Trader's Workbook team from the public description of the Anthropic Design Plugin (Apache-2.0, anthropics/knowledge-work-plugins). It is not the plugin's own text. Adapted for this product: an INR trading journal for Indian traders.

Use when a design is ready for engineers (Neha Joshi, Siddharth Patil) and needs a spec they can build from.

## Spec contents

1. Overview: the goal, the user, where the screen sits in the product.
2. Layout: grid, spacing, alignment, and how it changes on a phone-sized screen.
3. Tokens used: colours, type, spacing, radius, in both themes.
4. Components: which ones, with their props and variants.
5. States and interactions: default, hover, focus, pressed, selected, disabled, loading, error, empty. What happens on click, keyboard use and focus order.
6. Edge cases: no data, one item, very many items, long names, large and negative numbers (for example ₹1,23,45,678.90 and −₹250.00), failed save, free plan limit reached, slow connection.
7. Accessibility: the relevant points from the WCAG 2.2 skill, including names for icon buttons and visible focus.
8. Motion: none by default. Respect reduced-motion settings.
9. Copy: the final text for every label, message and empty state (use the UX copy skill).
10. Acceptance criteria: a checklist a tester can tick.
11. Open questions for the CEO or engineers.

## Rules

State what is known and what is assumed. Never invent measurements that were not provided.
