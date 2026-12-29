# Changelog

All notable changes are documented here, following Keep a Changelog.

## Unreleased

## 0.2.0 - 2026-12-29

### Added

- Timestamped ticket state history in tracked `.history` sidecar files with
  `work history ID` to inspect transition timelines.
- `work start ID --setup-branch` to create or check out an epic/group branch and
  start it in one explicit, preflighted step.
- Interactive `work done ID --from-wip` confirmation for accepting a WIP story or
  task directly when a reviewer explicitly opts in from a terminal.
- Generated Bash completion (`work completion work` plus `work setup --completion`
  instructions) that completes subcommands, flags, and board ticket IDs.

### Changed

- Transition history lives in sidecars instead of inline `## History` blocks, so
  `work show` and agent reading context stay focused on current state, evidence,
  and handoffs.
- Agent-only review (`reviewer` set to `agent` or another non-human agent) now
  continues from implementation into a real review pass without pausing for a
  manual model/session switch; human-owned reviews and explicit "stop at review"
  instructions still pause. Review acceptance still stops at `implemented` without
  committing or pushing.
- Merge cleanup commits mention only the epic being integrated; ticket authoring
  and reading templates trim inline history for cleaner resume context.

### Fixed

- Bash completion preserves quoted `--root=...` spellings with spaces and
  special characters, and tests pass on Python 3.10 as well as 3.12/3.13.

### Compatibility

- Draft-format change: current writers store state history in `.history` sidecar
  files rather than inline `## History` sections. Legacy inline history is read
  losslessly and migrates automatically on the next ticket write, transition,
  commit, integration, or archive restoration; reads alone never rewrite files.
  Avoid alternating old 0.1.0 and new 0.2.0 writers on the same board.
- Git commits, branch creation/switching, merges, and publication remain explicit
  authorized actions. No third-party Python packages are required (Python 3.10+).

## 0.1.0 - 2026-11-08

### Added

- Editable Markdown groups, epics, stories, and tasks, with child status folders,
  explicit dependencies, implementer/reviewer ownership, and acceptance evidence.
- A dependency-free Python 3.10+ CLI for creating, finding, validating, and moving
  tickets through backlog, WIP, review, implemented, and done.
- Scoped work queues: `work list` finds the current branch's epic;
  `--epic`, `--all`, `--status`, and computed `--ready` select other queues.
- Read-only `work preflight` checks execution branches, ancestor/dependency gates,
  ownership, and dirty paths before implementation or commits.
- Reviewed ticket commits retain done records. Epic/group integration preserves
  them before a separate final-base cleanup; journals support interrupted commits
  and merges without rewinding progress. Push remains explicit.
- Git-native archived-ticket lookup and reopening, including missing parent
  chains, squash-safe integration, and batched history reads.
- Copy-based project installation, an executable launcher, explicit PATH setup,
  project-local agent skills, and linked OpenCode ticket-preparation commands.
- Focused authoring, lifecycle, Git, installation, and contribution documentation,
  workflow regression tests, and an archive-history benchmark.

### Compatibility

- This first public release consolidates the unpublished 0.1.0/0.2.0 drafts.
  `work list` defaults to the current epic's backlog stories/tasks; use
  `work list --all` for the complete live board.
- The supported archive is committed accepted ticket files in Git history.
  Prototype message-only archives and automatic board conversions are unsupported;
  commit messages do not substitute for retained ticket content.
- Acceptance is explicit and review-gated; neither a script nor a parent status
  automatically accepts children. Git setup, integration, and publication require
  authorization. No mandatory service or third-party Python package is required.
