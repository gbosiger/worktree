---
{
  "id": "T-d87dad08",
  "kind": "task",
  "title": "Document concurrent epic work with Git worktrees",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Document concurrent epic work with Git worktrees

Maintainers developing sibling epics in parallel need to keep each branch's work isolated without losing track of the shared group and its integration path. Add a practical guide for this workflow to `docs/GIT.md`.

## Scope

Build on the existing branch, preflight, and container-integration guidance. Use two sibling epics based on one WIP group branch as the worked example. Keep the focus on creating and using separate Git worktrees and coordinating branch-local ticket state; T-6bab2842 remains responsible for the broader terminal-workflow walkthrough.

## Acceptance criteria

- [x] The guide gives runnable `git worktree` commands for two distinct epic branches based on the same group branch, and identifies which worktree to use for each epic's ticket and Git operations.
- [x] The guide explains that a branch can be checked out in only one worktree and directs each epic's operations to its corresponding worktree.
- [x] The guide explains that ticket state is branch-local, not live-synchronized between worktrees, and warns against concurrent edits to the same branch or ticket.
- [x] The guide distinguishes `work start` from creating a Git worktree.
- [x] The example shows how to check the selected epic's branch/base with `work preflight` and how accepted sibling epics flow back to the group through the documented integration process.
- [x] Verify the commands in a disposable repository with two sibling epics and separate worktrees; record the checks performed and any limitations in the guide or handoff.

Requirements: [Branches and execution context](../../../../docs/GIT.md#branches-and-execution-context), [Integrate a container](../../../../docs/GIT.md#integrate-a-container).

## Handoff

Independent review PASS. Actual worktree:
`/home/gbo/Projects/worktree-tickets-E-f44b10c1`, branch
`feature/E-f44b10c1-terminal-workflows`, base `master`. Both roles are `agent`;
the user explicitly requested this fresh review and authorized completion.
Task moves from review to implemented through reviewer acceptance; parent
E-f44b10c1 remains WIP. No epic acceptance or sibling changes.

Read AGENTS.md, work-execute, this ticket, parent intent, lifecycle/integration
rules, and the actual `docs/GIT.md` diff. Preflight passed on the intended branch.
The initial overlapping board reads briefly produced a lock warning; the lock
was absent on inspection and a serial preflight passed without recovery/removal.
Inspected dirty paths against HEAD: they are the guide and this task's status,
criteria, handoff, and history changes. Preserved them; changed only this task's
review record. No actual-workspace Git switches, resets, stashes, commits,
merges, pushes, or edits to the master checkout.

Personally verified all six criteria:

- `docs/GIT.md:120-183`: independently extracted the five Bash fences from the
  current guide, not the implementer's transcript. `bash -n` and embedded Python
  parsing passed; executing the exact blocks in order with `bash -ex` exited 0.
  Launcher explicitly used the disposable current project via `--root .`.
  New lab: `/tmp/opencode/worktree-siblings.yYocZF`; group G-292b9c7a,
  Alpha E-cf0446a0, Beta E-0c09d23f. Three distinct checkouts remained on
  `group/demo`, `epic/alpha`, and `epic/beta`. Both source epic parents equal
  `62944e512ed8a738d010fab0c895af6562b83f60`, whose board has one WIP group
  and two backlog sibling epics with base `group/demo`.
- `docs/GIT.md:84-100,194-205`: each epic's CLI, edits, staging, commit, and merge
  executed from its own directory. Independently attempted a second checkout
  of `epic/alpha`; Git refused with exit 128 and the existing Alpha directory.
  Alpha preflight from Beta refused with exit 1, actual `epic/beta`, expected
  `epic/alpha`, and base `group/demo`; refs/checkouts remained unchanged.
- `docs/GIT.md:208-214,307-312`: asserted source worktrees retain their sibling's
  backlog state after integration while the group has both done epics. No
  hand-copied tickets or status synchronization. Inspected explicit warnings
  against concurrent same-branch/ticket/history edits and shared-ancestor edits.
- `docs/GIT.md:89-100`: plain starts in the runnable guide changed lifecycle
  state without creating/switching branches/worktrees; explicit `git worktree
  add` did the isolation. The text correctly distinguishes opt-in
  `start --setup-branch` as an in-place branch setup, not worktree creation.
- `docs/GIT.md:176-200,221-304`: successful preflights reported the actual
  group/epic branch and base. Both epics underwent explicit review, evidence-backed
  acceptance, staged commit/dry run, and merge/dry run. Accepted source commits
  `cd414549d9f8` and `fc78ea0eae86` landed as second parents of two-parent merges
  `1d2256fd3aae` and `c69f7c35e80e`. Asserted group remains WIP, both done
  trees retained byte-for-byte with source Markdown/history, and each history
  contains created/started/reviewed/accepted/committed. Both deliverables match;
  all three boards validate and all checkouts are clean. No remote is configured.
- Reproducible guide and limitations inspected; all five local Markdown
  links/anchors in `docs/GIT.md` resolve, including installation and recovery.
  `./work --root . check`: 28 tickets valid. `git diff --check`: passed.

Independent evidence: `/tmp/opencode/T-d87dad08-independent-guide.sh`,
`/tmp/opencode/T-d87dad08-independent-guide.log`,
`/tmp/opencode/T-d87dad08-independent-assertions.py`, and
`/tmp/opencode/T-d87dad08-independent-assertions.log`.
The implementer's `/tmp/opencode/T-d87dad08-demo-final.log` was not used as proof.
Temporary artifacts are supplementary; the repository's five fences reproduce
the workflow without them.

Limits: documentation/ticket-only scope; full unit suite not rerun in this review.
The disposable lab simulates roles in one shell and overlaps WIP epic lifetimes,
not simultaneous writers or independent human review. Installed-project execution,
`--setup-branch` execution, dirty-target refusal, conflicts/recovery, publication,
and final group acceptance/cleanup remain unexercised; they are accurately
described or linked, not claimed as demonstrated. No blocking findings.

Next actor: coordinating session may explicitly commit this accepted task when
authorized. Acceptance queues implemented; it does not commit, publish, accept
the parent, or authorize sibling work in this review.


## Acceptance record

2026-11-14T23:15:37+00:00 — agent: Independent review: all five docs/GIT.md worktree-guide blocks executed unchanged with exit 0 in /tmp/opencode/worktree-siblings.yYocZF; verified common WIP-group fork, matching directories/preflights, duplicate-checkout and wrong-branch refusals, branch-local sibling snapshots, explicit acceptance/commit, two two-parent retained integrations with group WIP, exact Markdown/history retention, clean valid boards, and five local links. ./work --root . check: 28 tickets; git diff --check passed. Evidence and limitations recorded in Handoff; no real-workspace Git mutations or epic/sibling acceptance.
