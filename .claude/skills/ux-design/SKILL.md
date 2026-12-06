---
name: ux-design
description: User experience and interface design - personas and journeys, information architecture, user flows, low-fidelity wireframes in text/Mermaid, UI specifications, design tokens and usability heuristics. Use when designing or critiquing how users interact with the product.
---

# UX design

## Deliverables (`project/design/`)

| File | Content |
|---|---|
| `journeys.md` | Key personas (from business-analyst) and their main journeys |
| `information-architecture.md` | Sitemap / navigation structure (Mermaid flowchart) |
| `flows/<flow>.md` | Step-by-step user flows, including error and empty paths |
| `wireframes/<screen>.md` | Low-fidelity wireframes as structured text or ASCII, one per screen |
| `ui-spec.md` | Design tokens, components, states and copy guidelines |

## Wireframe format (text-based, implementable)

```markdown
# Screen: Login  (route: /login)   Stories: STORY-001, STORY-004
Layout: centered card, max-width 400px
1. Heading "Sign in"
2. Email field (label "Email", type email, required)
3. Password field (label "Password", show/hide toggle)
4. Primary button "Sign in" (full width; disabled + spinner while submitting)
5. Link "Forgot password?" -> /reset
States: error banner above form ("Email or password is incorrect"), locked-out message, loading
Responsive: same layout on mobile; 16px side padding
```

## Design tokens (`ui-spec.md`)

Define a small, consistent system: colour roles (primary, surface, text, success, warning, danger) checked for contrast, a type scale, a spacing scale (4/8 px), radii, shadows and breakpoints. Developers use tokens, never raw values.

## Usability heuristics (Nielsen) to check every design against

1. Visibility of system status  2. Match the real world  3. User control and freedom (undo, cancel)
4. Consistency and standards  5. Error prevention  6. Recognition over recall
7. Flexibility and efficiency  8. Minimalist design  9. Help users recover from errors  10. Help and documentation

## Rules

- Design every state: loading, empty, error, success, partial data, no permission.
- Write the microcopy: buttons are verbs ("Save invoice"), error messages say what happened and how to fix it.
- Mobile-first and accessible by default (see the accessibility-wcag skill).
- Every screen links to the stories it serves. Do not add features without a story; propose them to business-analyst instead.
