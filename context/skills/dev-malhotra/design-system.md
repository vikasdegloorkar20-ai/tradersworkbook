# Skill: Design system

Source: written by the Trader's Workbook team from the public description of the Anthropic Design Plugin (Apache-2.0, anthropics/knowledge-work-plugins). It is not the plugin's own text. Adapted for this product: an INR trading journal for Indian traders.

Use to audit, document or extend the product's design system: tokens, components, patterns.

## Audit steps

1. Inventory what is visible: colours, type scale, spacing, corner radius, icons, and components (buttons, inputs, tabs and segmented controls, cards, tables, badges, empty states, dialogs).
2. Look for naming drift (the same thing called two names) and one-off values that should be tokens (colours, sizes, spacing typed by hand).
3. For each component list its states: default, hover, focus, pressed, selected, disabled, loading, error, empty.
4. Check the dark and light themes both have every token.
5. Check money, dates and numbers follow one format (rupees, Indian digit grouping such as ₹1,00,000.00).

## Documenting a component

Purpose. Anatomy. Variants. States. When to use and when not to. Accessibility notes. Example copy.

## Extending

Reuse before inventing. Add a token instead of a one-off value. Name by purpose (for example text-muted) rather than by look. Write down why a new component is needed.

## Output

An audit table: Issue, Where, Impact, Fix. Without the code, mark findings from screenshots as [Seen] and the rest as [Needs check].
