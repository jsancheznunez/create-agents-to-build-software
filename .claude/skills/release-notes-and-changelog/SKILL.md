---
name: release-notes-and-changelog
description: Semantic versioning, Keep a Changelog format, writing user-facing release notes from stories, bugs and commits, and the release checklist. Use when preparing a release or summarising what changed.
---

# Release notes and changelog

## Versioning (SemVer)

`MAJOR.MINOR.PATCH`. MAJOR is for breaking changes (API, data, config), MINOR for new backwards-compatible features, PATCH for fixes. Pre-1.0 products may break in MINOR versions, but say so.

## CHANGELOG.md (Keep a Changelog)

```markdown
# Changelog
All notable changes to this project are documented here.

## [Unreleased]

## [1.2.0] - 2026-12-05
### Added
- Password reset by email (STORY-004).
### Changed
### Deprecated
### Removed
### Fixed
- Expired reset links were accepted (BUG-007).
### Security
```

Sources: completed stories and tasks in `project/backlog.md`, closed bugs, and `git log --oneline <last-tag>..HEAD` (Conventional Commits map to the sections: `feat` -> Added, `fix` -> Fixed). Write each entry for humans: what changed for the user, not internal refactors.

## Release notes (`docs/releases/<version>.md` or the GitHub release body)

1. **Headline:** one or two sentences about what this release means for users.
2. **Highlights:** the top 3 features, each with a sentence and a link to the user manual.
3. **Fixes.**
4. **Breaking changes and upgrade steps** (required whenever MAJOR changes, or any migration or config change).
5. **Known issues.**

## Release checklist

- [ ] QA report PASS for the release scope, with no open S1 bugs.
- [ ] CI green on the release commit.
- [ ] Version bumped in the manifest(s).
- [ ] CHANGELOG `[Unreleased]` moved to the new version with today's date.
- [ ] Release notes written. Installation guide, configuration reference and user manual updated.
- [ ] Migrations and upgrade steps documented.
- [ ] **The CEO's approval of the final deliverables **and of the release/deployment itself** (delivery-workflow, step 9) received** before merging, tagging, publishing or deploying.
