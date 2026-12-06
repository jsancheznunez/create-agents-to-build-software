---
name: threat-modeling
description: Lightweight threat modeling with STRIDE - identify assets, trust boundaries and data flows, enumerate threats, rate risk, and define mitigations and security requirements. Use when designing a new system or feature, especially anything touching auth, payments, personal data, file uploads or external integrations.
---

# Threat modeling

Output: `project/security/threat-model.md`, updated per major feature. Findings are recorded as `SEC-###`.

## Four questions

1. **What are we building?** A data-flow diagram (Mermaid) showing actors, processes, data stores, external systems and **trust boundaries** (internet / app / database / third party).
2. **What can go wrong?** Apply STRIDE to each element and data flow that crosses a boundary.
3. **What are we going to do about it?** Mitigate, accept (with human sign-off), transfer, or avoid.
4. **Did we do a good job?** Each mitigation becomes a requirement, a task or a test, and QA verifies it.

## STRIDE

| Threat | Property violated | Typical examples | Typical mitigations |
|---|---|---|---|
| **S**poofing | Authentication | Credential stuffing, forged tokens | MFA-ready auth, rate limits, signed short-lived tokens |
| **T**ampering | Integrity | Modified requests, SQL injection | Server-side validation, parameterised queries, signatures |
| **R**epudiation | Non-repudiation | "I never placed that order" | Audit logs with actor, time and action |
| **I**nformation disclosure | Confidentiality | IDOR, verbose errors, leaky logs | Object-level authz, generic errors, encryption, log scrubbing |
| **D**enial of service | Availability | Unbounded queries, huge uploads | Pagination caps, size limits, rate limits, timeouts |
| **E**levation of privilege | Authorisation | Role tampering, admin endpoints exposed | Deny by default, server-side role checks, least privilege |

## Risk rating

Likelihood (1-3) x Impact (1-3) gives a score: 7-9 is High (must fix before release), 4-6 is Medium (fix or get explicit acceptance), 1-3 is Low (backlog).

## Threat table

| ID | Element / flow | STRIDE | Threat | L | I | Risk | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|---|---|---|
| SEC-001 | POST /password-resets | I | Account enumeration via different responses | 3 | 2 | 6 | Identical response + timing | software-developer | OPEN |

## Hand-offs

- Mitigations become ACs or tasks: tell business-analyst or software-architect.
- Verification becomes tests: tell qa-tester.
- Accepted risks need a human decision: report NEEDS_DECISION.
