---
{
  "id": "T-f7d4aef3",
  "kind": "task",
  "title": "Define a timestamped ticket state history format",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Define a timestamped ticket state history format

Define a history entry a person can read and a future timeline can order.

## Scope

Record the agreed format in the maintained format and lifecycle docs so S-56c90e4f can implement it. Walk one story from creation through review, commit, archive, and reopen. Show how a reader distinguishes a missing old event from an observed transition and how events stay ordered when the clock repeats.

## Acceptance criteria

- [x] Examples show ordinary transitions, a return from review, and reopening an archived ticket.
- [x] The format explains tied timestamps, manual edits, old tickets, and partial writes.
- [x] The format names the ticket kinds that record history and specifies the first entry, if any, for a newly created ticket.

Requirements: [History format](../../../../docs/requirements/terminal.md#history-format).

## Handoff

Implemented review fixes in maintained docs; rechecked acceptance criteria.

Changes made:

- `docs/FORMAT.md`
  - Event syntax: `created` now explicitly records `to <status>` and has no
    `from`, matching the table, example, and initial-entry rule.
  - `reopened` row and prose now cover three cases: ordinary reopen to
    `backlog`, archive restoration to `backlog`, and reopening completed/
    accepted ancestors to `wip`. Container moves still do not produce
    descendant events.
  - Main lifecycle example now returns to WIP, then shows a second WIP ->
    review before acceptance, making the example coherent.
  - Added a second example showing accepted ancestors reopened to `wip` from
    both `done` and `implemented`.
  - Archive/restore continuity: `archived from <status>` retains the prior
    status as the record; the next event's `from` may match that retained
    status. Defined what the retained record means.
  - Added "Existing tickets adopted by a new toolkit": first observed event is
    the first transition the new toolkit records; no synthetic `created`
    timestamp; matching endpoints do not prove a complete history.
- `docs/LIFECYCLE.md`
  - Fixed the relative link to `FORMAT.md#ticket-state-history`.

Acceptance criteria rechecked: all three boxes now satisfied.

Checks:
- `./work preflight T-f7d4aef3` passes.
- `./work --root . check`: `OK: 27 tickets`.
- `git status --short` shows `docs/FORMAT.md`, `docs/LIFECYCLE.md`, the
  T-f7d4aef3 move from backlog to review, and a pre-existing epic README
  handoff update; no code changes, including none in `.work/tools/work.py`.

Independent re-review by agent: PASS. Personally read the current docs, this
handoff, the diff, all three checked criteria, and
`docs/requirements/terminal.md#history-format`. All six findings are fixed:
the story re-enters review before acceptance; `created` consistently has only
`to`; archive restoration and automatic accepted-ancestor reopening to WIP are
specified and illustrated without descendant events for container moves;
archive continuity retains the prior status; older tickets start with the first
observed transition without synthetic creation timestamps or completeness
inferred from matching endpoints; the lifecycle link resolves to
`docs/FORMAT.md#ticket-state-history`.

Reviewer checks: preflight passed on retry after a transient lock disappeared;
a read-only Python check verified all nine story events' endpoint continuity,
including archive/restore, the resolved lifecycle link, and the explicit planned
S-56c90e4f label. Inspected the diff: no `.work/tools/work.py` change. No remaining
blockers; all three checked criteria are supported by the maintained docs.

Branch/worktree: `feature/E-f44b10c1-terminal-workflows` in
`/home/gbo/Projects/worktree-tickets-E-f44b10c1`.
Selected ticket: accepting into implemented with this independent review evidence.
Epic E-f44b10c1 remains WIP. Next action: stop; no commit, dependent work, or epic
acceptance is authorized by this review.

## Acceptance record

2026-11-14T15:17:55+00:00 — agent: Independent re-review: personally read current docs/FORMAT.md, docs/LIFECYCLE.md, terminal requirements, ticket handoff and diff. Verified all six fixes: second review before acceptance; consistent created-to syntax; archive restoration and accepted-ancestor WIP events without descendant move events; retained-status archive continuity; first observed event/no synthetic creation/incomplete matching endpoints; resolved FORMAT.md#ticket-state-history link. All three checked criteria supported. Read-only Python assertions passed for nine-event example continuity, link resolution and planned S-56c90e4f label. Preflight passed; no .work/tools/work.py diff. Epic remains WIP.
