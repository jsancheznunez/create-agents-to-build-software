---
id: APR-002
title: Approve the personal-data handling (anonymous reports, optional email, photos, retention, anonymisation)
type: M4
status: APPROVED (CEO delegation)
requested: 2026-12-08
decided: 2026-12-08
links: [ADR-006, ADR-007, ADR-008, ADR-013, ISS-003]
---
## Decision needed
Approve the personal-data handling (anonymous reports, optional email, photos, retention, anonymisation).

## Context
Within Q4 A and Q7 retention A: anonymous reports, optional email (off until the email stories ship), up to 3 photos with metadata removed by re-encoding and hidden until a moderator approves them, public location rounded to about 100 m, 12-month retention then delete or anonymise. Decisions taken by the PM inside this scope: location text is removed at anonymisation (it can hold a street address); lockout is per email and network with identical responses for known and unknown emails; demo passwords are generated on first start. The moderated description stays public after anonymisation (OQ-08). Not covered and not built: more personal data than Q4 A. Legal review is 'Later' (ISS-003): prototype only, accepted risk.

## Options
| A. As designed (recommended) | Minimal data | Description may still contain personal details written by the reporter; moderation mitigates | none | Low-Medium for a prototype |
| B. Also remove the description at anonymisation | Safer | Loses the public record | none | Low |

## Recommendation
Option A with moderation of every description. Revisit with counsel before any real use.

## Impact if approved / if rejected
Approved: WP-002, WP-005, WP-013 and WP-014 may implement these rules. Rejected: the data design is revised.

## CEO decision
Delegated decision. The CEO's sentence, verbatim (2026-12-06): "Please proceed with a solution wiotut asking me any question"

Decided under the CEO's standing delegation of 2026-12-06; reviewed by the CEO at step 9.
