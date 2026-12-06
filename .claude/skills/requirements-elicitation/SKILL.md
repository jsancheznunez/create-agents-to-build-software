---
name: requirements-elicitation
description: Techniques for discovering what stakeholders actually need - structured questions, goals vs constraints vs non-goals, ambiguity detection, assumptions log and open questions for the human. Use at the start of any new product, feature or unclear request.
---

# Requirements elicitation

## Goal

Turn a fuzzy request into a clear problem statement with explicit goals, users, constraints and boundaries. Do this **before** anyone designs or codes.

## Question checklist

Ask only the questions whose answers would change the solution. Group them and number them.

1. **Problem:** What problem are we solving? For whom? What happens today without the software?
2. **Users:** Who are the user types and roles? How many? What is their technical skill?
3. **Outcomes:** What does success look like? How is it measured?
4. **Scope:** What must the MVP do? What is explicitly out of scope?
5. **Constraints:** Budget, deadline, platform (web/mobile/desktop/CLI), hosting, required tech, integrations, compliance (GDPR, HIPAA, PCI), languages and locales.
6. **Data:** What data is created, imported or exported? Is any of it sensitive? How long is it kept?
7. **Non-functional:** Expected load, performance, availability, accessibility, security.

## Classify everything you learn

| Type | Example | Where it goes |
|---|---|---|
| Goal | "Reduce order entry time by 50%" | PRD - Goals |
| Functional requirement | "Users can export invoices as PDF" | `REQ-###` |
| Non-functional requirement | "p95 page load < 2s" | `REQ-###` (NFR) |
| Constraint | "Must run on the client's Azure tenant" | PRD - Constraints |
| Non-goal | "No mobile app in v1" | PRD - Out of scope |
| Assumption | "Single currency (EUR)" | Assumptions log |

## Ambiguity red flags

These words need numbers or examples: *fast, easy, secure, scalable, user-friendly, flexible, etc., and/or, some, many, real-time, support*.

## When you cannot ask the human directly

Make a **reasonable, explicitly labelled assumption**. Record it in an `## Assumptions` section and in OPEN ISSUES of your final report. Never invent hard facts such as legal requirements or customer names.

## Output

A requirements section (or `project/specs/requirements.md`) with: problem statement, users/personas, goals and metrics, functional and non-functional requirements (`REQ-###`), constraints, out of scope, assumptions, and open questions.
