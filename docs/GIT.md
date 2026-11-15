# Git workflow

## Branches and execution context

Default epic branch: `feature/E-<id>-slug`, based on `main` or the actual default
branch. Record actual `branch` and `base_branch` in epic metadata. Optional group
branches may use `feature/G-<id>-slug` or a long-lived name such as
`release/0.2.0`; child epics record that group branch as their integration base.
Stories may share the epic branch or use child branches.

Before execution edits/status changes, run `work preflight ID`. This read-only
command validates the board and reports actual Git branch/worktrees, dirty paths,
target branch/base, owners, ancestor statuses, dependency blockers, and the
outermost-first backlog start order. It makes no files, locks, objects, or refs.
An explicit task/story branch wins; otherwise use the epic's recorded branch/base.
An explicit leaf branch uses its own base when set, otherwise its epic's base.
Group-only work uses its group branch. Recorded branch/base targets must exist
locally. Non-Git projects skip branch checks but still validate the board/gates.

Exit status 0 means mechanical checks passed, not that execution is authorized.
`BLOCKED` findings require resolution; `Decision` findings require judgment,
including inspecting the diff for dirty-work ownership and establishing roles.
Use `work preflight ID --for commit` for authorized Git work: it checks the same
branch context but leaves lifecycle/acceptance eligibility to
`work commit ID --dry-run`, so a done ticket is not treated as new implementation work. This
does not change commit selection's current-branch fallback for unset branches.
Missing targets, detached HEAD, mismatches, and uncertain dirty-work ownership
block execution until a concrete setup plan is authorized.
Do not relabel metadata to bless a wrong checkout or commit mixed-epic work as a
workaround. Rerun preflight after setup/context changes and report actual context
with ticket/ancestor statuses in handoffs.

Preflight observes without acquiring a toolkit lock; it refuses execution when
a board lock or commit journal is present but never removes or recovers either.
It is a point-in-time check, not protection from concurrent Git/editor writes.

Branch creation, checkout, worktree creation, stash, relocation, commits, merging,
and publication are explicit Git actions. An implementation request does not
authorize setup mutations, and commit authorization is not push authorization.
Status commands never switch branches, stage, commit, push, or merge.
`work start ID --setup-branch` is the one explicit opt-in that authorizes a
bounded local branch switch for a backlog epic or group; see [Branch setup on
start](#branch-setup-on-start). Plain `work start` and every other
status/review command keep their non-Git default.
`work merge ID` is explicit authorization for its documented local integration
and target-worktree setup, not acceptance or publication.

## Branch setup on start

For a backlog epic or group, `work start ID --setup-branch` proposes a branch
and base, then creates/checks out the branch before starting only that
container. It is an explicit opt-in: ordinary starts, review returns, leaf
tickets, and other status commands still never switch branches.

- Proposals honor a recorded `branch`/`base_branch`, otherwise a WIP parent
  group's recorded branch and a default derived from the repository's actual
  local default (a local `refs/remotes/origin/HEAD` first, then the repository's
  own `init.defaultBranch`, then a lone `main`/`master`), refusing real ambiguity and never
  guessing or fetching. A known default whose local branch is missing is refused
  with guidance rather than silently substituted by another branch.
  A recorded child base that conflicts with a WIP parent group's recorded branch
  is refused rather than silently bypassing group setup; a missing group branch
  is explained and refused.
- Only a completed setup records actual targets and starts the item. A
  `--dry-run` prints the proposal and changes no files, index, refs, or objects.
- Setup refuses dirty work, detached HEAD, non-Git requests, missing/option-like
  branch/base names (names starting with `-` are rejected to prevent Git option
  injection), other-worktree conflicts, and blocked ancestors/dependencies.
- The board is branch-local, so after a switch the command re-reads and
  revalidates the complete target-board ancestry, dependencies, and recorded
  targets before writing. A changed/ineligible target is refused without
  overwriting it or its history.
- A failed switch can still change Git: the command records whether the proposed
  ref existed before the attempt, then reports the observed resulting HEAD (still
  on the source, on the target, an unexpected branch, or detached) and whether the
  target ref is newly created, pre-existing, or absent, with safe recovery guidance
  (e.g. `git checkout <source>`) that resets, deletes, and rolls back nothing
  automatically. It never infers branch creation from HEAD alone; if HEAD cannot
  be inspected it says so and points to manual checks. Refusals and dry runs
  append no history.

## Two sibling epics in separate worktrees

Use one worktree for the WIP group branch and one for each epic branch. A branch
can be checked out in **only one worktree**: inspect `git worktree list` before
setup, use its existing directory if already checked out, and never bypass the
guard with `--force`. Separate terminals do not provide isolation by themselves.

These are three different operations:

- `work start ID` changes only ticket state in the current checkout. It creates
  neither a branch nor a worktree.
- `work start ID --setup-branch` explicitly creates/checks out a branch for a
  backlog group/epic **in the current worktree**, then starts that container.
  It does **not** create another worktree. Do not use it in the group worktree
  to set up parallel epic work; it would switch that worktree away from the group.
  It also refuses a branch already checked out elsewhere.
- `git worktree add -b BRANCH DIRECTORY BASE` creates a separate checkout on a
  new branch based on `BASE`, without starting any tickets. For an existing,
  unoccupied branch use `git worktree add DIRECTORY BRANCH` (no `-b`).

### Disposable setup and ownership

The following Bash blocks run in order in one shell (Python 3.10+ and Git
required). They create a **new disposable repository**, not branches in the
toolkit checkout. All commits/merges below are local and explicitly requested;
there is no push or remote. The two sample epics each deliver one text file, with
no child tickets. Real epics still need their own implementation, child completion,
and independent review; this lab only demonstrates the mechanics.

Start in the **toolkit checkout** to capture its absolute launcher path. The
`work` function explicitly targets the current project directory, not the
toolkit's own board. In an installed project, instead run `./.workkit/work`
from **each worktree's project root**; `./work` exists only in a toolkit checkout.
Commit the installed `.workkit/` and its setup files before branching so each new
worktree contains that pinned launcher (see [installation](INSTALLATION.md)).
Do not assume a relative launcher in the group directory will work from an epic
directory. Keep the exported IDs/paths when moving between terminals.

```sh
set -eu
TOOLKIT=$(pwd -P)                     # toolkit checkout, before changing directory
test -x "$TOOLKIT/work"
mkdir -p /tmp/opencode
LAB=$(mktemp -d /tmp/opencode/worktree-siblings.XXXXXX)
export TOOLKIT LAB
work() { "$TOOLKIT/work" --root . "$@"; }
git init -b main "$LAB/group"
cd "$LAB/group"                       # group worktree (initially main)
# Identity/signing settings apply only to this disposable repository.
git config user.name "Worktree Demo"
git config user.email "worktree-demo@example.invalid"
git config commit.gpgsign false
git commit --allow-empty -m "Initialize disposable worktree demo"
work init
GROUP=$(work create group "Sibling worktree demo")
ALPHA=$(work create epic "Alpha file" --parent "$GROUP")
BETA=$(work create epic "Beta file" --parent "$GROUP")
export GROUP ALPHA BETA
printf 'Group: %s\nAlpha: %s\nBeta: %s\nLab: %s\n' "$GROUP" "$ALPHA" "$BETA" "$LAB"
work assign "$GROUP" --implementer demo-integrator --reviewer demo-reviewer
work assign "$ALPHA" --implementer demo-alpha --reviewer demo-reviewer
work assign "$BETA" --implementer demo-beta --reviewer demo-reviewer
```

Record branch/base targets and concrete criteria **before epic preflight**. This
edits only the three freshly generated lab templates; existing project tickets
should be edited in place without replacing their prose or losing history.
Creation has already written `.history/` sidecars: leave them intact and stage
them with `.work` throughout.

```sh
# Still in $LAB/group.
python3 - <<'PY'
import json
import os
from pathlib import Path

specs = [
    (os.environ["GROUP"], "group/demo", "main", "Both epic files are integrated."),
    (os.environ["ALPHA"], "epic/alpha", "group/demo", "alpha.txt contains alpha."),
    (os.environ["BETA"], "epic/beta", "group/demo", "beta.txt contains beta."),
]
for identity, branch, base, criterion in specs:
    path, = Path(".work").rglob(f"{identity}-*/README.md")
    _, header, _ = path.read_text().split("---", 2)
    meta = json.loads(header)
    meta.update(branch=branch, base_branch=base)
    body = f'# {meta["title"]}\n\n## Acceptance criteria\n\n- [ ] {criterion}\n'
    path.write_text("---\n" + json.dumps(meta, indent=2) + "\n---\n" + body)
PY
work check
git add .work
git commit -m "docs: prepare sibling demo board [$GROUP]"
git switch -c group/demo
work preflight "$GROUP"               # group/demo -> main; backlog group
work start "$GROUP"                   # plain start; no Git switch
git add .work
git commit -m "docs: start demo group [$GROUP]"
git worktree list
git worktree add -b epic/alpha "$LAB/alpha" group/demo
git worktree add -b epic/beta "$LAB/beta" group/demo
git worktree list
```

Both epics branch from the same committed **WIP group** snapshot. The group
worktree remains on `group/demo`; do not switch it to either epic branch. Missing
branches would block execution preflight, so explicit Git setup precedes the
execution gate. A passing gate still requires authorized roles and scope.

### Work in the matching epic directory

```sh
cd "$LAB/alpha"
work preflight "$ALPHA"               # epic/alpha -> group/demo; group WIP
work start "$ALPHA"                   # start only Alpha

cd "$LAB/beta"
work preflight "$BETA"                # epic/beta -> group/demo; group WIP
work start "$BETA"                    # start only Beta
```

Stop on `BLOCKED` or unexplained dirty paths; resolve ownership, then rerun
preflight. Run each epic's edits, tests, review transitions, staging, commits,
and `work merge` from **its own directory**, never its sibling's or the group's.
Each terminal needs the same launcher/ID variables above if using separate shells.

Ticket state is **branch-local, not live-synchronized**. Both epic worktrees
initially see their sibling in backlog, even after the other terminal starts it.
The group worktree also sees backlog epics until integration. Do not “fix” these
snapshots by copying tickets or status folders. Designate one owner per branch
and selected ticket; never concurrently edit the same branch/ticket (including
its history sidecar), even through different tools. A common group ancestor is
not permission to change it independently from both epic worktrees.

The next two blocks finish the tiny lab deliverables. Check only the stated
criterion after running its test. The reviewer portion belongs to the assigned
reviewer **after actual review**; the `demo-reviewer` name is a demonstration
role, not evidence that a separate person reviewed the work.

```sh
cd "$LAB/alpha"
work preflight "$ALPHA"               # own WIP move is expected dirty work
printf 'alpha\n' > alpha.txt
test "$(cat alpha.txt)" = alpha
python3 - <<'PY'
import os
from pathlib import Path
path, = Path(".work").rglob(f'{os.environ["ALPHA"]}-*/README.md')
text = path.read_text()
assert "- [ ] alpha.txt contains alpha." in text
path.write_text(text.replace("- [ ] alpha.txt contains alpha.",
                             "- [x] alpha.txt contains alpha."))
PY
work review "$ALPHA"
# Reviewer: inspect alpha.txt and the selected ticket; repeat the stated test.
test "$(cat alpha.txt)" = alpha
work done "$ALPHA" --by demo-reviewer --evidence "Lab check: alpha.txt contains alpha"
git diff --check
work preflight "$ALPHA" --for commit
git add .work alpha.txt               # includes moved tickets AND history sidecars
git diff --cached                    # inspect exactly what will be committed
work preflight "$ALPHA" --for commit
work commit "$ALPHA" --dry-run
work commit "$ALPHA"                  # accepted epic becomes committed done
# Integration target must be clean; do not discard/stash someone else's work.
test -z "$(git -C "$LAB/group" status --porcelain)"
work merge "$ALPHA" --dry-run
work merge "$ALPHA"                   # no-ff into group/demo; retain done tree
```

Serialize integrations: do not edit the group worktree or integrate Beta while
Alpha's merge is running. If the target has unrelated changes, stop and have
their owner finish or safely relocate them under explicit authorization.
`work merge` reuses a clean existing target worktree (here `$LAB/group`), or
creates an isolated temporary target if none exists. It leaves the source epic
checkout on its branch. For conflicts/failures use the
[integration journal/recovery instructions](#integrate-a-container), not a reset.

Beta can finish from its original snapshot; it does **not** need a hand-copied
Alpha tree or a preliminary merge of the group into its branch:

```sh
cd "$LAB/beta"
work preflight "$BETA"                # Beta WIP; Alpha still backlog HERE
printf 'beta\n' > beta.txt
test "$(cat beta.txt)" = beta
python3 - <<'PY'
import os
from pathlib import Path
path, = Path(".work").rglob(f'{os.environ["BETA"]}-*/README.md')
text = path.read_text()
assert "- [ ] beta.txt contains beta." in text
path.write_text(text.replace("- [ ] beta.txt contains beta.",
                             "- [x] beta.txt contains beta."))
PY
work review "$BETA"
# Reviewer: inspect beta.txt and the selected ticket; repeat the stated test.
test "$(cat beta.txt)" = beta
work done "$BETA" --by demo-reviewer --evidence "Lab check: beta.txt contains beta"
git diff --check
work preflight "$BETA" --for commit
git add .work beta.txt
git diff --cached
work preflight "$BETA" --for commit
work commit "$BETA" --dry-run
work commit "$BETA"
test -z "$(git -C "$LAB/group" status --porcelain)"
work merge "$BETA" --dry-run
work merge "$BETA"                    # retain Beta AND already-landed Alpha

cd "$LAB/group"                       # inspect integrated state on group/demo
work check
work show "$GROUP"                    # remains WIP, not implicitly accepted
work show "$ALPHA"                    # done, retained inside WIP group
work show "$BETA"                     # done, retained inside WIP group
work history "$ALPHA"                 # includes creation through commit
work history "$BETA"
test "$(cat alpha.txt)" = alpha
test "$(cat beta.txt)" = beta
git log --oneline --merges -2         # two explicit two-parent integrations
git merge-base --is-ancestor epic/alpha group/demo
git merge-base --is-ancestor epic/beta group/demo
test -z "$(git status --porcelain)"
```

The merge reconciles the selected epic while preserving target-side group and
sibling lifecycle state. History sidecars travel with the retained records;
never delete/truncate them or copy only Markdown to force a merge. Divergent
selected-ticket content/history requires explicit reconciliation, not overwriting.
Alpha's original checkout still has its old Beta snapshot, and Beta still has
its old Alpha snapshot: integration does not synchronize source worktrees.

Stop here with the group WIP. Only after all group work is independently reviewed,
explicitly accepted, and committed on `group/demo` should `work merge "$GROUP"`
perform final-base squash integration and separate cleanup on `main`. Do **not**
redirect grouped epics to `main`, clean up their individual retained trees, or
copy done tickets onto the group as a substitute for merge ancestry. See
[Integrate a container](#integrate-a-container) for the retained policy and final
group gate. No step implicitly pushes, deletes branches, or removes worktrees.

## Commit messages

Use `type(scope): description [TICKET-ID]`, for example:

```text
feat(search): support title queries [S-1234abcd]
```

For multiple items, list every ID in a readable body or Tickets footer. Preserve
IDs through squash/merge and PR summaries. Never stage indiscriminately or
discard unrelated edits, and do not change the user's Git identity/configuration.

## Commit implemented work, retain done records

Approval (`work done ID --by REVIEWER --evidence TEXT`) queues a ticket in
`implemented/`. `work commit [ID ...]` generates a short subject and one ID/title
list from selected implemented tickets, commits already-staged changes, and moves
those tickets to `done/` without deleting them. Done records are not selected again.
A selected container includes eligible queued descendants and carries previously
done children with it. Active work and tickets assigned to other branches are
never silently included. An unset ticket branch selects the current branch.

```sh
work commit --dry-run                 # preview queue, retained paths, and message
work commit T-1234abcd T-5678abcd      # commit this queued work; retain tickets
work commit --push                    # explicit upstream-only publication
work merge E-a1b2c3d4 --dry-run        # preview integration plus automatic cleanup
work merge E-a1b2c3d4                  # integrate and clean up in two base commits
work merge G-11223344                  # final release integration and cleanup
```

Commit dry runs list each selected ticket ID with its exact planned retained
done path, including moves of selected ancestor containers. These planned paths
are separate from the already-staged changes shown in the same preview.

Tickets must be staged byte-for-byte without Git filters, with .work at the Git
root. The command commits **all already-staged changes**; stage only authorized
work. Unrelated unstaged files remain unchanged. Unknown ancillary files,
symlinks, conflicts, missing identity, detached HEAD, unstaged board files, and
stale selections fail rather than losing content. `--dry-run` changes no files,
index, refs, or objects. Hooks and signing are honored; modifying hooks are
outside the supported transaction contract. Unexpected results retain the
journal rather than resetting refs or discarding concurrent work.

Tracked `.history/.ID.history` sidecars are owned lifecycle files, not arbitrary
ancillary data. Stage them with `.work`; the exact owned paths and regular-file
bytes are validated like tickets. Commit journals include their bytes/modes for
rollback and recovery. Container moves carry them; final integration saves archive
events in the pre-cleanup tree. Fresh base-only clones can explicitly read history
and restore it on reopen. See [FORMAT.md](FORMAT.md#ticket-state-history) for
lossless legacy migration and divergent-history refusal/reconciliation.

`--push` requires a configured upstream. It never force-pushes, publishes extra
tags, recurses into submodules, or uses mirror remotes. If push fails, the local
commit remains successful; retry `git push`, not `work commit`.

Before ticket moves, a journal at `.work/.commit-journal.json` is fsynced with
original/expected file bytes, modes, index, branch, HEAD, tree, and message.
Ordinary failure restores implemented tickets and original staging. After
interruption, inspect any stale `.work/.lock`, then use `work commit --recover`
alone. Recovery verifies the exact commit, preserves concurrent edits, and never
creates a commit or rewinds a ref. The same recovery command handles cleanup
transactions used by merge; unknown journal formats require manual recovery.
Pending commit journals block mutations, while readable boards still permit
show/history/list/check.

## Integrate a container

`work merge ID` accepts an epic or group. Both require the recorded source branch,
a different existing local `base_branch`, clean source/target checkouts, and a done container whose descendants
are all committed done records. It uses an existing clean target worktree or
creates an isolated temporary one, leaving the source checkout/branch unchanged.

| Container | Recorded destination | Integration | Records afterward |
| --- | --- | --- | --- |
| Epic with a parent group | WIP group's branch | Explicit two-parent merge commit (`--no-ff`) | Retained under the group's `done/` |
| Standalone epic or group | Final base branch | Squash commit, then separate cleanup commit | Archived in final-base file history |

Each container needs its own explicit approval and ticket commit. Landing an epic
does not accept the group or require its siblings to be finished. The target's
group/sibling lifecycle state is preserved; intermediate source edits to unrelated
board state or divergent changes to the selected tree are rejected for explicit
reconciliation. Final integration carries nonconflicting unrelated board changes
as ordinary Git merging does, and cleanup still removes only the selected tree.
Regular merge ancestry lets a reopened, re-approved, committed epic land follow-up
changes without replaying earlier work. An unchanged, already-landed acceptance is
rejected. Follow-ups still require the group to be WIP.

For final integration:

1. Squash-merge into the base and commit **with the full completed ticket tree**.
   Previously archived children are materialized first, preserving old feature
   archives even when their snapshot history is squashed away.
2. Automatically make a separate cleanup commit removing only that container tree.
   Its parent contains every record, so a fresh base-only clone can show/reopen
   tickets and restore their parents without feature history. Archived descendants
   are restored recursively, including epics and their children inside a group.

Final group integration checks that each accepted epic revision is present through
merge ancestry and its accepted ticket contents match. A newer local epic tip must
be integrated first; if its branch has been deleted, a retained merge parent must
prove the accepted revision. Do not manually copy done epic files onto a release
branch as a substitute for integration.

Example (branches must already exist and metadata must record these targets):

```text
G-11223344: branch release/0.2.0, base_branch main
  E-a1b2c3d4: branch feature/search, base_branch release/0.2.0
  E-55667788: branch feature/filters, base_branch release/0.2.0
```

On each epic's branch, approve/commit it and run `work merge EPIC`. The group
stays WIP with both done trees retained as they land. On `release/0.2.0`, explicitly
review/approve/commit the group only after every descendant is done, then run
`work merge G-11223344` to integrate and clean up on `main`.

Keep these two base commits separate; never squash integration and cleanup
together. No implicit push, source-branch deletion, or approval occurs. Repeating
an already-cleaned acceptance is rejected rather than re-merging it.

A durable journal in Git's common directory (`worktree-tickets/merge-ID.json`)
records the target worktree and exact integration/cleanup results. A conflict or
failed hook leaves that worktree/journal available. Resolve/stage conflicts there,
then run `work merge ID --recover`; it resumes the pending phase without
duplicating a successful merge. Failed cleanup retains the integration snapshot
and retries cleanup only. Dry runs create no target worktree or journal, and
recovery dry runs only display the saved journal. Both integration policies use
the same validation, journal, recovery, and cleanup machinery. Existing version-1
standalone epic journals remain recoverable; new version-2 journals also record
retention policy and the reconciled branch-local board tree. Unknown versions
remain untouched for inspection.

Non-interactive signing needs an existing agent. Locks coordinate local toolkit
commands, not arbitrary Git/editor writes: do not concurrently edit selected
files, target worktrees, or refs. Shallow/missing history fails explicitly when
needed; the toolkit never fetches automatically. No Git configuration is changed.

## Reading deleted tickets and reopening parents

`work show ID` and `work reopen ID` find accepted done files removed by ordinary
Git commits too. Neither the deletion subject nor message needs an ID or archive
marker. Filenames contain IDs; saved files contain titles, content, and parent IDs.

For manual archival, commit accepted done files before deleting them, and remove
them only after integration. Deleting newly staged files before their first
commit does not preserve them in reachable history. Prefer the retained
`work commit` followed by `work merge` workflow for squash safety.

Reopening follows saved `parent` IDs to the epic and optional group. Missing
archived containers are restored to WIP, the selected ticket to backlog, and
siblings stay unchanged. Parents may have disappeared in different commits.
Missing/unaccepted parents fail rather than inventing replacements; existing
files and completed-dependent guards remain protected.

Lookup uses Git-native first-parent file diffs for every reachable commit,
including side branches and merge results, with batched blob reads.
It builds a compact in-memory ticket-change lookup, not a persistent database or
one subprocess per commit. Each command still reads history, so lookup is not
constant-time. Commit messages do not determine completion: only accepted files
removed from reachable committed trees supply archive records.

Run `python3 tests/benchmark_archive.py` for reader timings/process counts on a
disposable packed repository (3,000 commits/2,000 tickets by default); use
`--batches 2000` for one deletion per ticket. This excludes CLI startup and board
validation. Read-only lookup changes no files, index, refs, or configuration.

## Compatibility and limits

The first-release contract is the retained commit queue and native file-history
archive described above. Prototype message-only archives and automatic board
conversions are not supported. Missing tickets require the original accepted
files, not a copied commit message; unsupported transaction journals are retained
for manual inspection rather than guessed at or discarded.

The board is branch-local, not a live cross-worktree assignment service. Run
`check` after moves/merges. A newly initialized unborn repository has no archives;
creation works before its first commit, but committing requires an existing HEAD.

Internal lookup helpers in `.work/tools/work.py` are
`archive_history(root, revision='HEAD')` and `resolve_archive(history, id, live=None)`.
They validate saved files, preserve full content/provenance, and never infer
approval from missing history.
