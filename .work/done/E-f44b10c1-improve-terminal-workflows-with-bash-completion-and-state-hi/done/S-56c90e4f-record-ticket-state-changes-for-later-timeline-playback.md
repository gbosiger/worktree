---
{
  "id": "S-56c90e4f",
  "kind": "story",
  "title": "Record ticket state changes for later timeline playback",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [
    "T-f7d4aef3"
  ],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Record ticket state changes for later timeline playback

A reviewer reopening an old ticket needs to see when it changed state and which transitions actually happened, including an earlier return for changes.

## Behavior

For a story that goes from WIP to review and back, retain both moves in order. Moving the enclosing epic can change the story’s path without changing its state. That path change adds no event to the story. Use the event format agreed in T-f7d4aef3, including its rules for older tickets.

## Acceptance criteria

- [x] A successful transition records the old state, new state, and time.
- [x] Preview, refusal, and rollback leave no invented transition.
- [x] Earlier history and acceptance evidence survive archive and reopen.

Requirements: [Recording transitions](../../../../docs/requirements/terminal.md#recording-transitions).

## Handoff

Independent re-review by agent: PASS. All three checked criteria are supported.
The remaining history-preservation blocker is fixed; this reviewer changed no
implementation code.

### Independent reproduction and review evidence

- Personally used `ReleaseWorkflowTests.setUp()` and `prepare(0)` on disposable
  boards, then ran public `./work --root BOARD start`, `review`, `start`, and
  `reopen` on alpha's task on `release/next` and committed those four transitions.
  From `epic/alpha`, both `merge EPIC --dry-run` and real `merge EPIC` exited 1:
  `Target has divergent history in the selected container; reconcile explicitly first`.
  Full repository file-byte snapshots, target HEAD/tree, and all four target
  events (`started`, `reviewed`, `returned`, `reopened`) were unchanged; no merge
  journal was created. The refusal happens before writes, not after history loss.
- Independently appended target-only `## Reviewer notes` after history.
  Dry-run and real merge both exited 1 for conflicting ticket moves/edits,
  preserving full repository snapshots, target refs, and the notes.
- Independently moved acceptance evidence after `## History`. Public check,
  dry-run, and real epic-to-group merge succeeded and preserved the evidence.
  A separate final-base fixture also successfully committed, archived, and
  reopened both task and epic with that heading order and acceptance intact.
- Earlier findings remain fixed: heading-absent acceptance with a literal prose
  mention records exactly one accepted event; intermediate retained integration
  does not invent archive events; later sections and acceptance evidence remain
  meaningful. Personally ran the relevant history and release regressions.
- `python3 -m unittest discover -s tests -p test_release.py -k test_merge_refuses_when_target_has_divergent_history -v`:
  1 passed.
- `python3 -m unittest discover -s tests -p test_history.py -v`: 9 passed.
- `python3 -m unittest discover -s tests -p test_release.py -v`: 18 passed.
- `python3 -m unittest discover -s tests -v`: 211 passed in 163.546s.
- `./work --root . check`: `OK: 27 tickets`. Acceptance dry-run passed.

The implementation description below is retained as context, not substituted
for the independent checks above.

### Fix: refuse merge when target history diverges from source

- **Location:** `.work/tools/work.py` (`merge_board_plan`).
- **Root cause:** `merge_board_plan` stripped `## History` before conflict
  detection and then returned the source subtree (`selected`) in place of the
  target records, so target-only transition events were silently overwritten
  even when metadata/prose matched the merge base.
- **Change:** Added `_history_lines()` helper to extract ordered history events.
  `merge_board_plan` now builds a source-side identity map from both live
  selected files and archived source records (needed because retained done
  records stay live on the source branch at a different path than the target
  backlog copy). For every target `.md` in the selected subtree that has a
  corresponding source record, it verifies the target history is a prefix of the
  source history. If the target contains events not present in source, the merge
  refuses with `Target has divergent history in the selected container; reconcile
  explicitly first` before any board write.
- **Preservation vs reconciliation:** The fix chooses refusal over silent
  overwrite. Explicit reconciliation (e.g., appending target events to the
  integrated result) is left to the user/agent; the merge no longer authorizes
  deleting real transitions merely because history is ignored in acceptance
  signatures.

### Regression added

- `tests/test_release.py::ReleaseWorkflowTests.test_merge_refuses_when_target_has_divergent_history`
  reproduces the reviewer's scenario: `prepare(0)`, switch to `release/next`,
  run `start`/`review`/`start`/`reopen` on alpha's task, commit, switch back to
  `epic/alpha`, then merge. It asserts the merge fails with the divergent-history
  message and that the target branch files are unchanged.

### Test tightened

- `tests/test_history.py::HistoryRecordingTests.test_history_mention_in_prose_without_heading_does_not_crash_done`
  now removes the `## History` heading again immediately before `work done`
  (after `start`/`review` recreated it), so the heading-absent acceptance path is
  actually exercised. Public `done` behavior is unchanged: it succeeds and records
  exactly one `accepted` event.

### Verification and criteria

- `python3 -m unittest discover -s tests -v`: all 211 passed in 163.277s,
  including the new divergent-history regression and the tightened heading test.
- `./work --root . check`: `OK: 27 tickets`.
- Criterion 1 supported: actual transitions record old/new status and UTC
  millisecond time.
- Criterion 2 supported: preview, refusal, and rollback leave no invented
  transition; the new refusal path is exercised in the regression.
- Criterion 3 supported: earlier history and acceptance evidence survive archive
  and reopen (`HistoryArchiveTests`), and target-only history is now protected
  during merge by the divergent-history refusal.

### Gaps / intentionally not implemented

- No automatic reconciliation of divergent histories: the merge refuses and
  requires explicit user/agent resolution. This matches the "refuse before
  overwriting" option in the expected behavior.
- The check compares events by exact string equality and order; a future format
  change that makes semantically equal events textually different would need to
  revisit the comparison.

### Branch/worktree and next action

`/home/gbo/Projects/worktree-tickets-E-f44b10c1`, branch
`feature/E-f44b10c1-terminal-workflows` (base `master`).
S-56c90e4f is accepted into implemented by this independent review;
epic E-f44b10c1 stays WIP; implementer=agent, reviewer=agent.
Next action: stop and return control to the requesting session.
No commit, push, merge of this workspace, sibling start, or epic acceptance.

## Acceptance record

2026-11-14T16:56:19+00:00 — agent: Independent re-review PASS: personally reproduced ReleaseWorkflowTests.setUp()/prepare(0), committed public target start/review/start/reopen transitions, then ran dry-run and real merge from epic/alpha. Both exited 1 for divergent history before writes; full repository bytes, target HEAD/tree, and all four target events unchanged; no merge journal. Target Reviewer notes after History also refused without writes. Acceptance evidence after History survived real retained merge and separate public commit/final archive/reopen. Heading-absent acceptance and retained integration regressions pass. New regression 1/1, history 9/9, release 18/18, full unittest suite 211/211 in 163.546s; board check OK 27 tickets. All three checked criteria independently supported; epic E-f44b10c1 remains WIP.

