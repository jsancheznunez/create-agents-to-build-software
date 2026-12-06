---
name: accessibility-wcag
description: Building and checking accessible interfaces to WCAG 2.2 level AA - semantic HTML, keyboard access, focus, labels, contrast, ARIA rules, motion and automated/manual a11y testing. Use when designing, implementing or testing any user interface.
---

# Accessibility (WCAG 2.2 AA)

## Build it in

| Area | Rule |
|---|---|
| Semantics | Use native elements (`button`, `a`, `label`, `nav`, `main`, `h1-h6` in order). Use ARIA only when no native element fits. |
| Keyboard | Everything works with the keyboard alone, in a logical tab order, with no keyboard traps. Escape closes dialogs. |
| Focus | Focus is always visible. Move it into dialogs and return it on close. Focused items are never hidden behind sticky headers (2.4.11). |
| Labels | Every input has a visible `<label>`. Icon-only buttons have an accessible name. Errors are linked with `aria-describedby`. |
| Contrast | Text at least 4.5:1 (large text 3:1). UI components and focus indicators at least 3:1. |
| Colour | Never the only way to convey meaning. Add text or icons. |
| Images | Meaningful images get descriptive `alt`. Decorative ones get `alt=""`. |
| Targets | Pointer targets at least 24x24 CSS px (2.5.8). Dragging has a single-pointer alternative (2.5.7). |
| Forms | Don't ask again for information already entered (3.3.7). Authentication without cognitive puzzles (3.3.8). |
| Dynamic content | Status messages use `role="status"` or `aria-live`. Respect `prefers-reduced-motion`. |
| Zoom | Usable at 200% zoom and 320 px width without horizontal scrolling (reflow). |
| Language | `<html lang="...">` is set. |

## Test it

- **Automated:** axe-core (e.g. `@axe-core/playwright`) on each page in e2e tests, plus an ESLint a11y plugin (`eslint-plugin-jsx-a11y`). Automation catches only about 30-40% of issues.
- **Manual smoke check per new screen:** tab through everything, operate it with the keyboard only, check focus order and visibility, zoom to 200%, check contrast, and read the headings outline.
- Record a11y defects as bugs with the WCAG criterion number (e.g. "1.4.3 Contrast").
