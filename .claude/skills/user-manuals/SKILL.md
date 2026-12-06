---
name: user-manuals
description: Writing end-user manuals and help content - task-based feature walkthroughs derived from user stories, screenshots, FAQs, glossary and plain-language explanations for non-technical users. Use when documenting how people use the product.
---

# User manuals

## Where they live

`docs/user/`:

```
index.md            what the product is, who it is for, a map of the manual
getting-started.md  first-run: sign up / log in, first key task in < 10 minutes
<feature>.md        one page per feature area, task-based
faq.md
glossary.md
```

## Derive content from the stories

Each user story becomes one or more **how-to** sections. The acceptance criteria tell you what the user sees, including the error and edge cases worth explaining. Write about what users do and see, never about the implementation.

## Feature page template

```markdown
# Managing invoices

You can create, send and track invoices from the **Invoices** page.

## Create an invoice
1. Select **Invoices > New invoice**.
2. Choose a customer. If the customer does not exist yet, select **Add customer**.
3. Add line items and select **Save draft**.

   Result: the invoice appears in the list with the status **Draft**.

> **Tip:** ...
> **Note:** Only users with the *Accountant* role can send invoices.

## Troubleshooting
| Problem | What to do |
```

## Style for end users

- No jargon. If a technical term is unavoidable, explain it and add it to the glossary.
- Put UI labels in **bold**, exactly as they appear on screen. Show menu paths with `>`.
- Begin each section with the user's goal, then the steps.
- Use screenshots where they help: store them in `docs/user/images/` with descriptive alt text, and take them after the UI is final.
- Mention permissions and roles where a feature is restricted.
- Write for accessibility too: no instructions that rely only on colour or position ("click the green button on the right").

## Keep it current

When a story changes or ships, update its manual page in the same release. The release checklist includes "user manual updated".
