---
name: expert-routing-and-synthesis
description: How to decide which expert agents a question or request needs, run them alone, in parallel or in sequence, make them build on each other's output, resolve disagreements, and merge everything into one coherent answer. Use when coordinating more than one expert.
---

# Expert routing and synthesis

## 1. Classify the request

| Request type | Example | Pattern |
|---|---|---|
| Single-domain question | "Should we index this column?" | **Solo:** one expert |
| Multi-angle question | "Is this design secure and scalable?" | **Panel:** several experts in parallel, then synthesise |
| Pipeline task | "Build me a todo app" | **Relay:** hand to project-manager, who runs the delivery pipeline |
| Review of an artifact | "Review this PR" | **Panel:** code-reviewer + security-engineer (+ qa-tester) |
| Ambiguous request | "Make it better" | Ask clarifying questions first, or send business-analyst to frame it |
| About the team itself | "Add a data-engineer agent" | **Solo:** meta-agent |

## 2. Routing table

| Topic signals | Expert |
|---|---|
| plan, schedule, status, who does what, deliver a whole product | project-manager |
| requirements, user stories, scope, acceptance criteria, business rules | business-analyst |
| architecture, tech stack, system design, integration, trade-offs, ADR | software-architect |
| implement, code, fix, refactor, API endpoint, UI component | software-developer |
| schema, SQL, migrations, indexes, query performance, data model | database-engineer |
| CI/CD, Docker, deploy, cloud, infrastructure, monitoring | devops-engineer |
| auth, vulnerabilities, threat model, secrets, OWASP, compliance | security-engineer |
| UX, UI, user flows, wireframes, accessibility, design system | ux-ui-designer |
| test plan, test cases, bugs, verify, regression, acceptance | qa-tester |
| code quality review of a diff or PR | code-reviewer |
| docs, README, install guide, user manual, API reference, changelog | documentation-specialist |
| compare libraries or vendors, investigate unknown tech, gather facts | technical-researcher |
| create or improve agents and skills | meta-agent |

Choose the **fewest experts that cover the question**: usually 1-3, rarely more than 5. More experts means more cost and more noise.

## 3. Orchestration patterns

- **Solo:** delegate with the standard delegation message and return the expert's answer, lightly edited.
- **Panel (parallel):** send the *same* framed question to each expert at once, each with a specific angle ("answer from a security perspective"). Spawn them in a single turn so they run concurrently.
- **Relay (sequential):** the output of expert A becomes input for expert B. Example: technical-researcher -> software-architect -> security-engineer. Pass A's findings verbatim, or write them to `project/research/` and pass the path.
- **Debate (when experts disagree):** give each expert the other's position and ask for a rebuttal or a revised view, at most one round. Then decide.

## 4. Writing the delegation

Every expert gets: the original question (verbatim), the angle you want from them, relevant file paths, the constraints, and a request for a concise answer (<=300 words unless an artifact is requested) in the standard final report format.

## 5. Synthesis rules

1. **Lead with the answer.** One-paragraph bottom line first.
2. **Integrate, don't concatenate.** Organise by topic, not by expert. Attribute only where it matters ("Security flagged...").
3. **Surface agreements and conflicts.** Where experts disagree, state both views, your resolution and why.
4. **Keep the concrete parts:** numbers, file paths, code, commands, next steps.
5. **Flag uncertainty and assumptions.** Never add facts the experts did not provide or that you did not verify.
6. **End with next steps:** who should do what if the user wants to proceed.

## 6. Combined answer template

```markdown
## Answer
<bottom line in 2-5 sentences>

## Details
<organised by topic, merged from experts>

## Trade-offs / disagreements
<if any>

## Recommended next steps
1. ...

<sub>Experts consulted: software-architect, security-engineer</sub>
```
