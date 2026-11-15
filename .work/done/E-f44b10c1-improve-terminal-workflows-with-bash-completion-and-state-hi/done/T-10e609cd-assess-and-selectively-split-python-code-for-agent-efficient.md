---
{
  "id": "T-10e609cd",
  "kind": "task",
  "title": "Decide whether to split the Python module",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Decide whether to split the Python module

Decide whether moving part of the Python module would make completion and history work easier to maintain.

## Scope

Compare the reading path for completion lookup, state writes, and archive preservation in the existing module and a plausible split. Use approximate lines or bytes and file crossings. Extract code only if the comparison justifies it. Hand the decision and any changed code locations to terminal workflow verification.

## Acceptance criteria

- [x] The comparison shows how much code a contributor must read and which files they must cross.
- [x] The decision explains why to keep or split the module. If code moves, installed and checkout entry points still work.

Requirements: [Python module layout](../../../../docs/requirements/terminal.md#python-module-layout).

## Handoff

Independent review PASS, 2026-11-14, by the fresh reviewer agent explicitly
requested for T-10e609cd. Both criteria verified personally; no blocking findings.
Accepted into implemented with `work done`; the epic is not accepted.

Personal verification:

- Read AGENTS.md, work-execute, this ticket and its WIP ancestor, the terminal
  requirements, lifecycle rules, the complete assessment and CONTRIBUTING diff.
  Serial `./work preflight T-10e609cd` passed in the recorded branch/worktree.
  The first parallel board reads coincided with a transient lock warning;
  serial rerun passed without removing locks. Dirty paths are the existing
  assessment, contributor link, task move/handoff and task sidecar; preserved.
- Executed the assessment's AST measurement block against actual runtime bytes:
  whole 3,627 lines / 182,658 bytes; shared 374 / 20,830; completion
  335 / 12,951; live writes 321 / 15,690; archive read/reopen 789 / 39,420;
  preservation 1,193 / 68,256. All embedded assertions passed, including the
  five cleanup/snapshot/publication functions (195 / 10,935) and three related
  policy/journal helpers (103 / 6,156).
- Independently recomputed selected AST spans and compared every table total
  and ownership subtotal; all matched and summed consistently. Preservation
  splits into work.py 1,077 / 62,909 and history.py 116 / 5,347.
- Inspected actual completion dispatch/board reads, persist rollback, archive
  first-parent sidecar lookup/reopen, retained file maps and recovery, and merge
  integration/final cleanup. Followed merge_command at 2920–2921 and 2997–3023
  into commit_prepare/apply, journaled files/modes/indexes, optional snapshot,
  deletion, and exact-publication-versus-rollback recovery. Confirmed version 3
  dispatch to retained recovery and that a snapshot alone still requires rollback.
  Supplemental AST checks verified 30 call edges and all 50 code-map symbols.
- Compared the plausible leaf split, explicit exclusions, imports, injected
  dependencies, representative crossings, common launcher treatment, installer
  copying, and file-based test imports against actual code. The keep decision is
  justified: relocation leaves preservation policy in orchestration and adds
  interfaces/navigation without reducing the focused definitions to understand.
  Bounded estimates do not pretend to count the complete transitive call graph.
- Checked the referenced regression locations and all 13 local links/heading
  anchors in docs/MODULE_LAYOUT.md and CONTRIBUTING.md; passed.
- `./work --root . check`: passed, 28 tickets. `git diff --check`: passed.
  `git diff --no-index --check /dev/null docs/MODULE_LAYOUT.md`: no whitespace
  diagnostics (exit 1 is the new-file difference).

Limits: documentation-only review; full suite and installed/checkout smoke tests
not rerun. No runtime, launcher, installer, or import locations changed.
No implementation edits, Git mutations, sibling starts, or epic acceptance.

Context: `/home/gbo/Projects/worktree-tickets-E-f44b10c1`, branch
`feature/E-f44b10c1-terminal-workflows`, base `master`; agent/agent roles.
Task accepted into implemented by the following acceptance record; parent
E-f44b10c1 remains WIP.

Next: T-6bab2842 should carry the keep decision and corrected preservation path
into checkout/installed-project verification when its remaining dependencies are
accepted and execution is authorized. It is not started by this review.


## Acceptance record

2026-11-14T22:49:02+00:00 — agent: Fresh independent review PASS: reproduced AST budgets (completion 335/12951, writes 321/15690, archive/reopen 789/39420, preservation 1193/68256 lines/bytes), independently matched table/ownership totals, traced cleanup snapshot/deletion/journal/publication/rollback and retained recovery, verified 30 call edges, 50 map symbols and 13 links/anchors. Keep-module comparison accounts for imports, file crossings and packaging; both criteria satisfied. Board check passed (28 tickets), git diff --check and new-doc whitespace check passed. Docs-only; no full suite or installed smoke rerun. Epic remains WIP.
