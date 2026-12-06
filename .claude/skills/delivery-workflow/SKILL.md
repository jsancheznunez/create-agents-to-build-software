---
name: delivery-workflow
description: The company's official 9-step delivery workflow, coordinated by the Project Manager - receive requirements, analyse, design (approved by the CEO), organise tasks, build, test and report bugs, fix, document, and present final deliverables for the CEO's approval. Defines who acts at each step, the inputs, outputs, exit criteria, loops and the final delivery package. Use whenever working on a delivery, to know which step you are in, what you must produce and who comes next.
---

# Delivery workflow (9 steps)

The **project-manager (PM) coordinates every step**. It assigns the work, checks the exit criteria, records progress in `project/status.md` and decides when to move on. No employee starts a step unless the PM assigns it. The **CEO** is the human who gave the requirements. They approve the final deliverables.

```mermaid
flowchart LR
  S1[1 Receive requirements<br/>PM] --> S2[2 Analyse<br/>Business Analyst]
  S2 --> S3[3 Design<br/>Software Architect]
  S3 --> A1{CEO approves design<br/>APR type M1}
  A1 -- approved --> S4[4 Organise tasks<br/>PM]
  A1 -- changes --> S3
  S4 --> S5[5 Build<br/>Software Developer]
  S5 --> S6[6 Test & report bugs<br/>QA Tester]
  S6 -- bugs --> S7[7 Fix issues<br/>Software Developer]
  S7 -- re-test --> S6
  S6 -- all pass --> S8[8 Documentation<br/>Documentation Specialist]
  S8 --> S9{9 Final approval<br/>PM presents to CEO}
  S9 -- changes requested --> S4
  S9 -- approved --> D([Delivered])
  D -. separate M7 approval .-> R([Publish / deploy])
```

## The steps

| # | Step | Lead | Supporting (PM decides if needed) | Input | Output (exit criteria) |
|---|---|---|---|---|---|
| 1 | **Receive project requirements** from the CEO | project-manager | — | The CEO's request | `project/brief.md` with the request verbatim, the clarified goals, constraints and assumptions. `status.md` created at step 1 |
| 2 | **Analyse the requirements** | business-analyst | ux-ui-designer (UI flows), technical-researcher (domain facts) | `brief.md` | `project/specs/` with requirements, PRD and stories with Given/When/Then ACs. Open questions are answered or listed |
| 3 | **Design the solution** | software-architect | database-engineer, devops-engineer, security-engineer, technical-researcher | Approved specs | `project/architecture/` with the overview, data model, contracts, ADRs (M1/M3 decisions `PROPOSED`) and `work-packages.md`. **Then the PM requests CEO approval of the design (APR type M1). Step 4 starts only when it is APPROVED** |
| 4 | **Organise development tasks** | project-manager | software-architect (technical questions) | Specs and design | `project/backlog.md` with `TASK-###` entries (owner, story, depends_on, files, priority, order) and a sprint plan |
| 5 | **Build the application** | software-developer | database-engineer (schema), devops-engineer (build and CI), code-reviewer (review of each task) | Ready tasks | Code and unit/integration tests on branches, hand-off notes, and an APPROVE verdict from the code-reviewer for each task |
| 6 | **Test the application and report bugs** | qa-tester | security-engineer (security testing on sensitive features) | Built and reviewed tasks, stories, ACs | `project/qa/reports/` with PASS/FAIL per AC, and `project/qa/bugs/BUG-###.md` for every defect |
| 7 | **Fix identified issues** | software-developer | database-engineer or devops-engineer for their own areas | Bug reports | A fix plus a regression test for each bug, then **back to step 6** for re-testing. Only QA closes bugs |
| 8 | **Prepare documentation** | documentation-specialist | business-analyst (glossary), devops-engineer (deployment and runbook) | The QA-passed build, specs, hand-offs | README, `docs/technical/` (install, configuration, API), `docs/user/` (manual), `CHANGELOG.md` and release notes |
| 9 | **Present the final deliverables for approval** | project-manager | — | Everything above | `project/delivery/final-report.md` presented to the CEO, with a final progress report. Wait for an explicit decision. Publishing or deploying needs a **separate** M7 approval |

## Rules

- **One coordinator.** Only the PM moves the delivery from one step to the next, after checking the exit criteria. Experts finish their step, report to the PM (handoff-and-reporting), and stop.
- **Approval (management-and-approval skill).** The CEO is the final decision-maker. The PM requests CEO approval (`APR-###`):
  - for the **solution design** after step 3, before any task is organised or built;
  - for **any other major implementation decision** (types M2-M6) whenever it comes up, at any step;
  - for the **final deliverables** at step 9;
  - **separately** for every **publish or deploy** action (M7).

  Work that depends on a pending approval doesn't start. Other questions are batched, and the CEO is asked only when they block progress.
- **The 6 ⇄ 7 loop.** QA reports bugs, the developer fixes them, and QA re-tests. If the same story fails 3 rounds, the PM escalates to the CEO.
- **Review inside step 5.** Every task gets a code-reviewer verdict before QA. After 2 rejected rounds, the software-architect arbitrates.
- **Ready for step 8** when every acceptance criterion passes, there are no open S1 bugs, and every open S2 bug is listed for the CEO's decision.
- **Changes after step 9.** When the CEO requests changes, the PM records them and routes them back: new or changed requirements go to step 2, design changes to step 3, and defects or small changes to step 4 (new tasks). Then steps 5 to 9 run again for the affected scope.
- **After approval.** Step 9 approval accepts the deliverables. It does **not** authorise publishing or deploying. Merging a release to `main`, tagging, publishing or deploying happens only after the CEO approves an M7 request for that exact release. Then the PM asks the devops-engineer (or the developer for simple projects) to do it. The CEO approval gate hook enforces this technically.
- **Fast lane.** For trivial changes (a typo, a one-line fix), the PM may compress the workflow to steps 4, 5, 6 and 9. Publishing still needs M7 approval.
- **Reporting throughout.** The PM sends the CEO a progress report at the end of every step, keeps the task tracker in `status.md` current, and logs every significant problem with proposed solutions in `project/issues.md` (management-and-approval).

## Status tracking

`project/status.md` always shows the current step:

```markdown
# Status - <project>
Current step: 6 - Test & report bugs        Updated: YYYY-MM-DD
| Step | Status | Owner | Output |
|---|---|---|---|
| 1 Receive requirements | DONE | project-manager | project/brief.md |
| 2 Analyse | DONE | business-analyst | project/specs/ |
| ... |
## Task tracker (Completed / In progress / Pending / Blocked, with counts)
## Approvals (APR register)
## Problems (ISS ids, see project/issues.md)
## Open bugs / Decisions / Risks / Questions for the CEO
```

## Final delivery package (`project/delivery/final-report.md`, step 9)

```markdown
# Final delivery - <project> - <version>
## 1. Summary            what was built, for whom, in 3-5 sentences
## 2. Requirements coverage
| Requirement / Story | Status | Evidence (test, QA report) |
## 3. How to run it      the commands (link to the installation guide)
## 4. Quality            test results (unit/integration/e2e), QA report link, bugs fixed, known open issues
## 5. Documentation      links to the README, technical docs, user manual, changelog
## 6. Design decisions   key ADRs, in one line each
## 7. Deviations & assumptions   anything that differs from the original request, and why
## 8. Approvals history
APR register: what the CEO approved during the project.
## 9. Decisions requested
- APR-### Final deliverables: reply APPROVE, or REQUEST CHANGES with your feedback.
- APR-### (optional) Publish/deploy <version> to <target>: reply APPROVE or REJECT. Nothing is published or deployed without this approval.
```

## Who uses this skill

Every employee. Find your step(s) in the table, deliver the listed output, then report to the PM. Do not start the next step yourself.
