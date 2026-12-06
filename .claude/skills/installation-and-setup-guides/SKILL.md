---
name: installation-and-setup-guides
description: Writing and verifying installation, setup, configuration and troubleshooting guides for developers and operators - prerequisites, step-by-step commands, verification and common errors. Use when documenting how to install, configure, run or deploy the software.
---

# Installation and setup guides

## Where they live

- `README.md`: a short **Quick start** (5 steps or fewer) that links to the full guides.
- `docs/technical/installation.md`: full installation for developers and self-hosters.
- `docs/technical/configuration.md`: every environment variable and setting.
- `docs/technical/deployment.md`: production deployment (with devops-engineer).
- `docs/technical/troubleshooting.md`: known problems and their fixes.

## Installation guide template

```markdown
# Installation

## Prerequisites
| Requirement | Version | Check with |
|---|---|---|
| Node.js | 22.x LTS | `node --version` |
| Docker | 24+ | `docker --version` |

## 1. Get the code
## 2. Configure environment
Copy `.env.example` to `.env` and set: (table of required variables)
## 3. Install dependencies
## 4. Set up the database
## 5. Run the application
## 6. Verify it works
Open http://localhost:3000 - you should see ...; run `npm test` - all tests pass.

## Next steps
## Troubleshooting
| Symptom | Cause | Fix |
```

## Configuration reference

Document each variable in a table: name, required or optional, default, example, description. Keep the table in sync with `.env.example`, and check this whenever either one changes.

## Rules

- **Test every command from a clean checkout** before publishing. A guide that was never run is a bug.
- Give commands for every supported OS where they differ (macOS/Linux/Windows), in separate code blocks.
- Show the expected output or result after each important step.
- Don't assume global tools that aren't listed as prerequisites.
- Placeholders are explicit (`<your-db-password>`). Never include real credentials.
- Version the guide with the software, and update it in the same change that alters setup.
