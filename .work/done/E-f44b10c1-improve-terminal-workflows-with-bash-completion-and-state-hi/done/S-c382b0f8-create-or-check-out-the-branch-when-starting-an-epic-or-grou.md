---
{
  "id": "S-c382b0f8",
  "kind": "story",
  "title": "Create or check out the branch when starting an epic or group",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Create or check out the branch when starting an epic or group

A maintainer starting a grouped release currently has to coordinate Git and board changes by hand. They should be able to preview both before starting.

## Behavior

For example, a release group is WIP on `release/next`. The maintainer wants to start its search epic on `feature/search`. Preview should show `release/next` as the base. After setup, the search epic records those two branches and moves to WIP. The other epic is still in backlog and can later start from the same release branch. Reuse an existing feature branch at its current tip.

## Acceptance criteria

- [x] Preview shows the branch and base. Opting in creates or checks out the branch and starts only that container.
- [x] Two sibling epics can start on distinct branches based on their WIP group.
- [x] When another worktree holds the target branch, setup identifies the conflict and the epic stays in backlog.
- [x] Plain start moves the ticket without switching branches.

Requirements: [Branch setup on start](../../../../docs/requirements/terminal.md#branch-setup-on-start).

## Handoff

**Independent review PASS (2026-11-14, agent).** Inspected the actual product
diff, tests, parent intent, requirements, lifecycle/Git docs, help, and option
completion; did not rely on checked criteria or the implementer summary.
No blocking findings remain. Accepted only this story into implemented;
E-f44b10c1 remains WIP. Next actor: coordinator, for remaining epic work.

Context: `/home/gbo/Projects/worktree-tickets-E-f44b10c1`, branch
`feature/E-f44b10c1-terminal-workflows`, base `master`, agent/agent roles.
Preflight passed before review edits (an initial transient `.work/.lock`
disappeared without intervention; subsequent checks passed). Dirty ownership
was inspected. No product/test/doc edits or real-workspace Git mutations were
made. Preserved the coordinator's epic README, S-a0efd326 and T-6bab2842.
All Git fault injection used disposable `/tmp/opencode` repositories.

### Independent evidence

- Exact reviewed failure through public `work --root ... start ID --setup-branch`:
  pre-create the proposed branch, install a post-checkout hook that repoints
  HEAD to `main`, deletes the target ref, and exits 1. Observed nonzero exit,
  HEAD on `main`, target absent, unchanged backlog board bytes and null recorded
  branch/base. Recovery now says **"already existed before this command but no
  longer exists"**, never retained/still-existing/newly-created, and gives
  manual recovery without recreating/resetting/deleting/switching back.
- Independently repeated with a newly created then deleted target: correctly
  reports "does not exist". Checked all existing/new × present/absent/error
  report combinations, and `_branch_ref_presence` exit codes 0/1/2/128/-9:
  present/absent/error/error/error. No false retention or creation assertions.
- Independent preview snapshot hashes of the entire disposable checkout,
  including `.git` index, refs and objects, were identical before/after.
  An explicitly conflicting child base was refused without changing any bytes.
  Repro script: `/tmp/opencode/review-S-c382b0f8-independent.py`;
  detailed outputs: `/tmp/opencode/review-S-c382b0f8-c57hht2r/evidence.json`.
- Focused: `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -p test_setup_branch.py -v`
  -> **35 passed in 11.865s**, including the three new regressions and existing
  eight-case new/pre-existing × source/target/detached/other HEAD matrix.
- Full: `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`
  (360000 ms timeout) -> **293 passed in 198.511s**.
- Acceptance coverage includes group/two-sibling branch setup, existing tip
  preservation, worktree conflict/backlog preservation, ordinary starts,
  actual-default selection/refusal, dirty/detached/non-Git/option-like refusals,
  ancestor/dependency gates and target-board revalidation. Help/completion and
  docs describe the same public opt-in; previews/refusals append no history.
- `./work --root . check` -> **OK: 28 tickets**; `git diff --check` -> clean.

Before-state inspection errors remain the previously documented out-of-scope
limitation; this review verified the requested observed after-state behavior.
No commit, push, sibling transition, or epic acceptance is authorized/performed.

## Acceptance record

2026-11-14T20:58:38+00:00 — agent: Fresh independent review: exact public-CLI pre-existing-ref deletion repro now reports absent with HEAD on main and unchanged backlog/null targets; six before/after report combinations and inspection exit codes verified; byte-identical preview and conflicting-group-base refusal; 35 focused tests passed in 11.865s including HEAD matrix; all 293 tests passed in 198.511s (360000ms timeout); board check OK 28; git diff --check clean. No blocking findings; epic remains WIP.

