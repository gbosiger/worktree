---
{
  "id": "S-0d70cfe1",
  "kind": "story",
  "title": "Mention only the epic in the merge cleanup commit",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Mention only the epic in the merge cleanup commit

A maintainer integrating several epics into the same base reads the history and sees two near-identical commits per epic: the integration commit and the cleanup commit each repeat the same `## Completed tickets` list. The repeated lists look alike, so it is hard to tell where one epic ends and the next begins.

## Behavior

After `work merge E-28d90d19` lands an epic, the cleanup commit names the epic and its archive action — for example `chore: archive completed container [E-28d90d19]` — and omits the ticket list. The integration commit keeps its full list, so every detailed list in the history belongs to a different epic. Archived tickets still reopen from the integration commit's files; the shorter message does not weaken recovery.

## Acceptance criteria

- [x] After integrating an epic, the cleanup commit names the epic and contains no ticket list.
- [x] The integration commit still lists every completed ticket.
- [x] `work show ID` and `work reopen ID` still resolve an archived ticket after the shorter cleanup message.

Requirements: [Cleanup message](../../../../docs/FORMAT.md#committed-records-and-file-history-archive).

## Handoff

Result: implemented. `work merge` final-base cleanup now uses a short message (`chore: archive completed container [ID]`) without a `## Completed tickets` list; the integration squash commit keeps the full list. Group final-base cleanup uses the same short message, naming the group ID. Epic-to-group retain merges are unchanged.

Paths changed:
- `.work/tools/work.py`: `commit_message` gained an `include_list` flag; merge cleanup calls it with `include_list=False`.
- `tests/test_retained.py`: new test asserts cleanup omits the list, integration lists tickets, and show/reopen still work.
- `docs/FORMAT.md`: cleanup example updated to the short container message; notes that the full list stays on the integration commit and is not a lookup index.

Commands and outcomes:
- `python3 -m unittest discover -s tests -v` → 199 tests passed.
- `./work check` → OK: 27 tickets.

Gaps: none identified.

Branch/worktree: `feature/E-f44b10c1-terminal-workflows` (base `master`) in `/home/gbo/Projects/worktree-tickets-E-f44b10c1`.

Independent review: PASS; no blocking defects found. Inspected the actual diff in `.work/tools/work.py`, `docs/FORMAT.md`, and `tests/test_retained.py`; product edits are limited to the cleanup-message behavior, its documentation, and its regression test.

Personally verified:
- `python3 -m unittest discover -s tests -p test_retained.py -v`: all 27 tests passed, including the new integration-versus-cleanup message test and the separate main-only clone archive show/reopen test.
- `python3 -m unittest discover -s tests -v`: all 199 tests passed in 155 seconds. An earlier run reached the 120-second tool timeout; the longer rerun completed successfully.
- Disposable `ReleaseWorkflowTests` fixture exercised via `TMPDIR=/tmp/opencode python3 -`: ordinary `work commit` retains its completed-ticket list; each epic-to-group integration adds one first-parent commit with no cleanup; final group integration lists all five completed records; group cleanup is exactly the one-line group-ID subject; all five archive records resolve.
- `./work --root . check`: OK, 27 tickets.

Nonblocking test caveat: `tests/test_retained.py:259-262` shows/reopens live retained feature-branch records, not archived base-branch records. Actual archived recovery is covered by the passing `test_fresh_main_only_clone_can_show_and_reopen_without_feature_history` and release restoration tests.

Epic E-f44b10c1 stays WIP. Review accepts only S-0d70cfe1 into implemented; no commit, push, merge, or epic acceptance is authorized.

## Acceptance record

2026-11-14T14:55:54+00:00 — agent: Independent review inspected actual work.py/FORMAT.md/test_retained.py diff. python3 -m unittest discover -s tests -p test_retained.py -v: 27 passed, including merge message regression and main-only clone archived show/reopen. python3 -m unittest discover -s tests -v: 199 passed in 155s. Disposable release fixture additionally confirmed ordinary work commit lists tickets, epic-to-group integration has no cleanup, final group integration lists all five records, and group cleanup is exactly its one-line group-ID subject. ./work --root . check: OK, 27 tickets. No blocking defects; test coverage caveat recorded in Handoff. Epic remains WIP.
