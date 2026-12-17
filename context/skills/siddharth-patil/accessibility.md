# Skill: Accessibility (WCAG 2.2)

Source: the "accessibility" skill supplied by the CEO (license MIT, author web-quality-skills, version 2.0). This copy is condensed: every rule, threshold and checklist is kept, but the long code examples are described in words. The pattern files it mentions (A11Y-PATTERNS.md, WCAG.md) were not supplied. Siddharth Patil applies this skill when he plans and runs accessibility tests and audits, and when he writes test cases for any page.

Description: Audit and improve web accessibility following WCAG 2.2 guidelines. Use when asked to "improve accessibility", "a11y audit", "WCAG compliance", "screen reader support", "keyboard navigation", or "make accessible".

Goal: make content usable by everyone, including people with disabilities. Based on WCAG 2.2 and Lighthouse accessibility audits.

## Evidence-led audit workflow

When a rendered page is available:

1. Run a live Lighthouse Accessibility audit when that capability is available; with Chrome DevTools MCP, use `lighthouse_audit`. Use mobile navigation mode for a general public page or snapshot mode when reloading would lose authenticated or user-created state.
2. Use failed audit nodes to localize the relevant component or template instead of searching the whole repository for generic patterns.
3. Inspect a rendered accessibility-tree snapshot for names, roles, states, landmarks, and heading structure; with Chrome DevTools MCP, use `take_snapshot`. Exercise the affected flow with the keyboard.
4. Fix the source, then re-run the same audit and manual interaction.

If the live tools are unavailable, use Lighthouse CLI or axe for automated coverage and complete the same manual checks. Automated tools detect only a subset of accessibility barriers: a score of 100 is not WCAG conformance, and a low score does not replace issue-level evidence.

## WCAG principles: POUR

| Principle | Description |
|---|---|
| Perceivable | Content can be perceived through different senses |
| Operable | Interface can be operated by all users |
| Understandable | Content and interface are understandable |
| Robust | Content works with assistive technologies |

## Conformance levels

| Level | Requirement | Target |
|---|---|---|
| A | Minimum accessibility | Must pass |
| AA | Standard compliance | Should pass (legal requirement in many jurisdictions) |
| AAA | Enhanced accessibility | Nice to have |

## Perceivable

### Text alternatives (1.1)

Images require alt text. Use descriptive alt text for meaningful images (for example, alt="Bar chart showing 40% increase in Q3 sales"). Decorative images use an empty alt (alt="") and role="presentation". Complex images get a longer description linked with aria-describedby.

Icon buttons need accessible names. An icon-only button has no accessible name: give it aria-label (for example aria-label="Open menu") with the icon marked aria-hidden="true", or add visually hidden text inside the button.

Visually hidden class: position absolute; width 1px; height 1px; padding 0; margin -1px; overflow hidden; clip rect(0,0,0,0); white-space nowrap; border 0.

### Color contrast (1.4.3, 1.4.6)

| Text size | AA minimum | AAA enhanced |
|---|---|---|
| Normal text (under 18px, or under 14px bold) | 4.5:1 | 7:1 |
| Large text (18px or more, or 14px bold or more) | 3:1 | 4.5:1 |
| UI components and graphics | 3:1 | 3:1 |

Low contrast example: #999 on #fff (about 2.5:1) fails. #333 on #fff (about 7:1) passes. Focus states need contrast too (3:1 against the background, WCAG 1.4.11): use :focus-visible with outline 2px solid currentColor and outline-offset 2px.

Do not rely on color alone. Do not show an error only with a red border. Use color plus an icon plus text: set aria-invalid="true" on the field, link an error message with aria-describedby, and show the message text (for example "Please enter a valid email address").

### Media alternatives (1.2)

Video needs captions (and descriptions where relevant) using track elements. Audio needs a transcript, for example in a details element.

## Operable

### Keyboard accessible (2.1)

All functionality must be keyboard accessible. Prefer native interactive elements (button, a href, form controls): they handle Enter and Space activation, focus, and assistive-technology semantics for free. Do not use a div with only a click handler: it is not focusable and has no keyboard activation. If you must use a non-interactive element, give it role="button", tabindex="0", a click handler, and a keydown handler for Enter and Space (with preventDefault). Never add this to a native button, which would double-trigger.

No keyboard traps. Users must be able to Tab into and out of every component. Use the native dialog element for dialogs because it handles focus trapping automatically.

### Focus visible (2.4.7)

Never remove focus outlines (no "*:focus { outline: none }"). Use :focus-visible for keyboard-only focus, with outline 2px solid currentColor and outline-offset 2px, or a brand colour verified at 3:1 or more against every background it lands on.

### Focus not obscured (2.4.11), new in 2.2

When an element receives keyboard focus, it must not be entirely hidden by other author-created content such as sticky headers, footers, or overlapping panels. At Level AAA (2.4.12), no part of the focused element may be hidden. Use scroll-margin-top and scroll-margin-bottom so focused items clear fixed or sticky bars.

### Skip links (2.4.1)

Provide a skip link so keyboard users can bypass repetitive navigation.

### Target size (2.5.8), new in 2.2

Interactive targets must be at least 24 by 24 CSS pixels (AA). Exceptions: inline text links, elements where the browser controls the size, and targets where a 24px circle centered on the bounding box does not overlap another target. Recommended comfortable size is 44 by 44.

### Dragging movements (2.5.7), new in 2.2

Any action that requires dragging must have a single-pointer alternative (for example buttons or inputs).

### Timing (2.2)

Allow users to extend time limits, for example a session-expiry warning with "Extend session" and "Log out" actions.

### Motion (2.3)

Respect the reduced-motion preference: under prefers-reduced-motion: reduce, set animation and transition durations to almost zero and disable smooth scrolling.

## Understandable

### Page language (3.1.1)

Set the language on the html element (lang="en"). Mark language changes inside the page with a lang attribute on the element.

### Consistent navigation (3.2.3)

Navigation must be consistent across pages. Use nav with an aria-label, and mark the current page with aria-current="page".

### Consistent help (3.2.6), new in 2.2

If a help mechanism (contact info, chat widget, FAQ link, self-help option) is repeated across multiple pages, it must appear in the same relative order each time.

### Form labels (3.3.2)

Every input needs a programmatically associated label (explicit, implicit, or instructional). A placeholder is not a label.

### Error handling (3.3.1, 3.3.3)

Announce errors to screen readers with role="alert" or aria-live, set aria-invalid="true" on invalid fields, and focus the first error on submit.

### Redundant entry (3.3.7), new in 2.2

Do not force users to re-enter information they already provided in the same session. Auto-populate from earlier steps, or let users select from previously entered values. Exceptions: security re-confirmation and content that has expired.

### Accessible authentication (3.3.8), new in 2.2

Login flows must not rely on cognitive function tests (remembering a password, solving a puzzle) unless at least one of these holds: a copy-paste or autofill mechanism is available; an alternative method exists (for example passkey, SSO, email link); or the test uses object recognition or personal content (AA only). Allow paste in password fields (autocomplete="current-password") and offer passwordless alternatives.

## Robust

### ARIA usage (4.1.2)

Prefer native elements: use button instead of div role="button", and a native checkbox instead of an ARIA checkbox. When ARIA is needed, use the correct roles and states (for example a complete tablist pattern for tabs).

### Live regions (4.1.3)

Use aria-live regions to announce dynamic content changes without moving focus.

## Testing checklist

### Automated testing

Prefer a live Lighthouse audit that returns failing rendered nodes directly. Otherwise run Lighthouse (accessibility category only) or axe-core from the command line.

### Manual testing

- Keyboard navigation: Tab through the entire page, use Enter and Space to activate.
- Screen reader: test with VoiceOver (Mac), NVDA (Windows), or TalkBack (Android).
- Zoom: content usable at 200% zoom.
- High contrast: test with Windows High Contrast Mode.
- Reduced motion: test with prefers-reduced-motion: reduce.
- Focus order: logical and follows visual order.
- Target size: interactive elements meet the 24 by 24 px minimum.

## Common issues by impact

Critical (fix immediately): missing form labels; missing image alt text; insufficient color contrast; keyboard traps; no focus indicators.

Serious (fix before launch): missing page language; missing heading structure; non-descriptive link text; auto-playing media; missing skip links.

Moderate (fix soon): missing ARIA labels on icons; inconsistent navigation; missing error identification; timing without controls; missing landmark regions.

## References

WCAG 2.2 Quick Reference (https://www.w3.org/WAI/WCAG22/quickref/); WAI-ARIA Authoring Practices (https://www.w3.org/WAI/ARIA/apg/); Deque axe Rules (https://dequeuniversity.com/rules/axe/).
