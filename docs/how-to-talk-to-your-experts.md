# How to Talk to Your Experts

There are three ways to put a question to the team:

| You want… | Ask… | How |
|---|---|---|
| One combined answer that draws on several experts | the **orchestrator** | `claude --agent orchestrator`, or "Use the orchestrator agent to …" |
| One expert's opinion | that **expert** directly | "Use the `<agent>` agent to …", or `@agent-<agent> …` |
| The whole team's view | the **orchestrator**, explicitly asking for every relevant expert | "Use the orchestrator agent and ask the whole team …" |

To get something **built** rather than answered, talk to the `project-manager`. It runs the 9-step delivery workflow and asks for your approval at the checkpoints (see the end of this page).

## 1. Several experts, one answer (through the orchestrator)

The orchestrator reads your question and picks the 1–3 experts it needs, up to 5 for broad questions. It then runs them in one of three patterns:

- **Panel:** the experts answer in parallel.
- **Relay:** one expert's output feeds the next.
- **Debate:** when experts disagree, each gets one rebuttal round.

Finally it merges the results into one answer that shows where the experts agree, where they disagree, and its recommendation. The rules are in the `expert-routing-and-synthesis` skill.

**Start it** in either of these ways:

```bash
claude --agent orchestrator
```

Or, in any Claude Code session in this repo, start your message with *"Use the orchestrator agent to …"*.

### Example prompts

**1. Choose a tech stack (Relay: research → design → security)**

```text
Use the orchestrator agent to recommend a tech stack for a small internal expense-tracking web app
(about 50 users, single server, receipts uploaded as images). I want the recommended backend,
database and hosting, the main security risks of storing receipts, and a rough effort estimate.
Give me one combined answer with a clear recommendation.
```

Likely experts:
- `technical-researcher`: current options and versions
- `software-architect`: stack and design
- `security-engineer`: risks of file uploads and personal data
- `database-engineer`: storage of receipts

**2. A release-readiness check (Panel)**

```text
Use the orchestrator agent to tell me whether the code on branch feat/tempconv is ready to release.
Look at code quality, test coverage against the acceptance criteria, security, and whether the
documentation is complete. Give me one go / no-go answer with the blocking issues listed first.
```

Likely experts: `code-reviewer`, `qa-tester`, `security-engineer` and `documentation-specialist`.

The orchestrator only advises. Releasing still needs your M7 approval through the project manager.

**3. A design question with trade-offs (Panel, then Debate if they disagree)**

```text
Use the orchestrator agent: should our to-do app keep its data in SQLite or move to PostgreSQL
when we add multi-user support? Consider data integrity, performance at 10,000 users, operating
cost and migration effort. If the experts disagree, show me both sides and your recommendation.
```

Likely experts: `software-architect`, `database-engineer` and `devops-engineer`.

**4. A user problem (Panel across product, UX and engineering)**

```text
Use the orchestrator agent: users say the sign-up form is confusing and many give up halfway.
Find out what is likely wrong and propose fixes, covering the requirements, the form design and
accessibility, and how hard each fix is to build. One combined answer, fixes ranked by impact.
```

Likely experts: `business-analyst`, `ux-ui-designer` and `software-developer`, plus `qa-tester` for how to verify the fixes.

**Tips for good orchestrator prompts**

- State the decision you need to make ("go / no-go", "which option") and the constraints (users, budget, deadline).
- Point to files when they exist: "see `project/specs/prd.md`".
- Ask for the shape of the answer: "one combined answer", "ranked", "show disagreements".
- To see which experts were used and why, add *"list the experts you consulted"*.

## 2. Ask one specific expert

Name the agent. Any of these forms works in a Claude Code session in this repo:

```text
Use the security-engineer agent to review the login flow in src/auth/ for OWASP Top 10 risks.
```

```text
@agent-database-engineer Is the index on tasks(due_date, priority) enough for the list query in todo/store.py?
```

```text
Ask the technical-researcher agent which Python versions are still supported upstream, with sources.
```

You can also start a whole session as one expert:

```bash
claude --agent software-architect
```

| Ask… | For… |
|---|---|
| `business-analyst` | requirements, user stories, acceptance criteria |
| `software-architect` | architecture, tech stack, data model, APIs, ADRs |
| `software-developer` | implementing or fixing code, with tests |
| `qa-tester` | test plans, testing a feature, bug reports |
| `documentation-specialist` | README, install guides, user manuals, release notes |
| `ux-ui-designer` | user flows, wireframes, UI spec, accessibility |
| `security-engineer` | threat models, security reviews, secret and dependency audits |
| `devops-engineer` | CI/CD, Docker, deployment, monitoring |
| `database-engineer` | schemas, migrations, indexes, slow queries |
| `code-reviewer` | an APPROVE / REQUEST_CHANGES review of a change |
| `technical-researcher` | sourced comparisons of libraries, vendors and standards |
| `project-manager` | plan, status, priorities, "who does what" |
| `meta-agent` | adding or improving agents and skills |

If a delivery is active (`project/status.md` exists), an expert you ask directly also reports what it did to the project manager's inbox, so the plan stays accurate.

## 3. Ask the whole team

The orchestrator normally keeps the panel small. To get every relevant expert, say so explicitly:

```text
Use the orchestrator agent and ask the whole team: what are the biggest risks in our plan to
launch the to-do app to 1,000 users next month? Bring in every expert whose area is affected
(product, architecture, development, QA, security, DevOps, database, UX and documentation).
Give me one combined answer: the top 5 risks ranked, who raised each one, and a proposed fix for each.
```

```text
Use the orchestrator agent for a full team review of project/architecture/overview.md: every
expert reviews it from their own angle, and you combine the findings into one prioritised list.
```

## 4. Get something built: the project manager

Questions go to the orchestrator. **Work** goes to the project manager:

```bash
claude --agent project-manager
```

```text
Build "todo", a Python command-line to-do list manager with SQLite storage: add, list, done,
delete and edit commands, invalid input exits with code 2, standard library only.
```

The project manager runs the 9-step workflow. You, as CEO, are asked to decide at these points:

| When | What you are asked |
|---|---|
| After step 3 (design) | APR M1: approve the solution design |
| Whenever a major decision comes up | APR M2–M6: scope, external services, data or security, deviations, cost or time |
| Step 9 | APPROVE or REQUEST CHANGES on the final deliverables |
| Before any publish or deploy | APR M7: a separate approval for that exact release |

Reply in plain words, for example *"APPROVE APR-001"* or *"APR-001: approved with changes: all errors exit 2"*. The project manager records your decision verbatim in `project/approvals/`.

To check progress at any time, ask:

```text
Use the project-manager agent to give me a progress report: completed and pending tasks,
approvals waiting for me, and open problems with proposed solutions.
```
