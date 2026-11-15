---
{
  "id": "S-5299cba3",
  "kind": "story",
  "title": "Complete work commands with relevant board ticket IDs",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Complete work commands with relevant board ticket IDs

A contributor working several directories below the board wants to send a ticket to review without opening a second terminal to look up the ID.

## Behavior

After typing a prefix for the review command, they see matching WIP tickets from the nearest board. When the ticket enters review it disappears from those suggestions and becomes eligible for the ordinary done suggestions. An explicit root selects a different board. A missing or unreadable board should leave the shell usable.

## Acceptance criteria

- [x] From a nested directory, review suggests WIP tickets. An explicit root changes the board.
- [x] After a ticket moves, the next completion reflects its new status.
- [x] Users can enable or disable completion in both supported installations.

Requirements: [Bash completion](../../../../docs/requirements/terminal.md#bash-completion).

## Handoff

Independent agent re-review passed on 2026-11-14. All three checked acceptance
criteria were personally reproduced; acceptance into implemented is authorized
for this story only. Epic E-f44b10c1 remains WIP.

### Independent reviewer evidence

Reviewed the actual runtime/launcher/documentation diff and new completion tests,
not just the implementer's account. Preflight passed after an initial transient
board lock disappeared; existing implementation and epic handoff edits were
preserved.

All five former blockers pass:

1. **Actual Bash roots:** spawned interactive Bash 5.3.20 through a PTY and
   typed literal Tab after `work --root "PATH WITH SPACES" review S-`,
   single-quoted and backslash-escaped variants. Each suggested only the WIP
   story on the explicit board, not the nearer board.
2. **Installation/setup:** ran `./work setup --completion` and
   `./.workkit/work setup --completion` in their original directories, then
   evaluated each printed line from a different nested directory. Verified
   registration, reachable absolute executable, and returned IDs. Both
   `--disable-completion` outputs identify the exact enable line; omitting it
   from a fresh Bash session leaves no registration. Ran real `setup --bin-dir`
   for both launchers and `work setup --completion` through those PATH links
   from an unrelated directory: `complete -p work` confirmed registration of
   `work`, not `./work`.
3. **Contexts:** literal Tab produced `story` for `create st`, WIP story IDs
   for `review --dry-run S-`, no unsupported `--root` for `review --ro`, and
   `completion` for `com`. Option tables contain no invented direct-acceptance
   or branch-setup flags.
4. **Parents:** literal Tab after `create epic --parent` returned groups;
   story/task returned epics; group returned no parents.
5. **Policy:** inspected `docs/INSTALLATION.md` for kinds/statuses,
   self-selection/dependency handling, live-only archive participation,
   <200 ms latency target, suggestions not granting permission, and deferred
   reviewer/evidence/dependency/merge/archive CLI checks.

Also reproduced nested-board WIP review suggestions, then moved the disposable
story with `review`: the very next actual Tab removed it from review suggestions
and included it in ordinary done suggestions. Board-file hashes, including
ticket history, were unchanged by completion; isolated `.bashrc` and
`.bash_profile` content remained unchanged by setup/completion. Disposable
shell evidence is under `/tmp/opencode/S-5299cba3-review-0fy9cr6e/`; acceptance
does not depend on retaining these temporary files.

Personal checks: `python3 -m unittest discover -s tests -v` passed all 241 tests
in 174.636 seconds, including every new regression;
`./work --root . check` returned `OK: 27 tickets`.

### Fixes for the five blocking findings

1. **Quoted explicit roots.** Added `_dequote_shell_word` and used it when
   parsing `--root` / `--root=` tokens in `_command_and_prefix`. It strips
   one layer of single quotes, double quotes, and backslash escapes without
   evaluating shell data (`$`, backticks, etc.). The completion script still
   passes raw `COMP_WORDS` to Python; Python now safely dequotes the path and
   selects the explicit board.

2. **Directory-independent enable/disable and correct PATH registration.**
   The launcher now records the original invocation in `WORK_CLI_INVOCATION`.
   `setup --completion` uses the resolved absolute launcher as the executable
   and derives the registration command from the actual invocation:
   - `work setup --completion` (PATH) registers `work`.
   - `./work setup --completion` registers `./work`.
   - `./.workkit/work setup --completion` registers `./.workkit/work`.
   The generated `eval` line embeds the absolute executable, so it works in
   startup files and from nested/unrelated directories. `COMPLETION_SCRIPT`
   separates `{exe}` (absolute, safely quoted) from `{cmd}` (registration).

3. **Fixed-value and option-context completion.**
   - `_positional_index` now stops before `cword`, so `create st<TAB>`
     suggests `story`.
   - Boolean options no longer force option completion; `review --dry-run E-`
     returns WIP IDs.
   - `--root` is removed from `COMMAND_OPTIONS`; it is only suggested before
     a subcommand. `review --ro<TAB>` no longer offers `--root`.
   - The public `completion` subcommand is added to `COMMANDS`.

4. **Parent kind completion.** The `--parent` value branch now inspects the
   kind already typed for `create`:
   - `create epic --parent` suggests groups.
   - `create story/task --parent` suggests epics.
   - `create group --parent` returns no suggestions.

5. **Completion policy documentation.** Updated `docs/INSTALLATION.md` with a
   policy table covering kinds, statuses, self-exclusion, and archive
   participation for `show`, `reopen`, `assign`, `depend`, `create --parent`,
   and `merge`; an interactive latency target (<200 ms on boards up to a few
   hundred tickets); the statement that suggestions never grant permission;
   and the reviewer/evidence/race checks left to the CLI.

### Regressions added

New tests in `tests/test_completion.py` (all fail on the reviewed behavior):

- `test_quoted_root_path_with_spaces_via_real_bash`: creates a board whose
  path contains spaces, generates the completion script, sources it in a
  real Bash 5.3.20 shell, and verifies the WIP story is completed when the
  root token is passed with literal double quotes.
- `test_path_setup_completion_registers_work_command`: symlinks `work` into
  a temp `PATH` directory, runs `work setup --completion` from an unrelated
  directory, evaluates the printed snippet, and asserts `complete -p work`
  shows the spec.
- `test_setup_completion_snippet_uses_absolute_executable`: verifies the
  checkout `eval` snippet contains the absolute launcher path.
- `test_installed_project_setup_completion_uses_absolute_executable`:
  installs the toolkit into a temp project and verifies `.workkit/work setup
  --completion` from an unrelated directory uses the absolute installed
  launcher path.
- `test_create_suggests_fixed_kind_values`.
- `test_boolean_option_before_id_does_not_suppress_completion`.
- `test_global_root_not_suggested_as_subcommand_option` and
  `test_global_root_suggested_before_subcommand`.
- `test_completion_subcommand_suggested`.
- `test_create_epic_parent_suggests_groups`.
- `test_create_story_parent_suggests_epics`.
- `test_create_group_parent_suggests_nothing`.

### Verification

- `python3 -m unittest discover -s tests -v`: **241 passed in 175.306s**.
- `./work --root . check`: **OK: 27 tickets**.
- Real Bash 5.3.20 invocation exercised for the quoted-root case.

### Branch/worktree and next action

Worktree `/home/gbo/Projects/worktree-tickets-E-f44b10c1`, branch
`feature/E-f44b10c1-terminal-workflows` (base `master`).
Story S-5299cba3 passed independent review and is accepted into implemented;
ancestor epic E-f44b10c1 remains WIP. Next actor: coordinating session for any
separately authorized commit or subsequent work. No commit, push, merge,
other-ticket transition, epic README edit, or epic acceptance was performed
by the reviewer.

## Acceptance record

2026-11-14T18:10:01+00:00 — agent: Independent re-review: personally inspected runtime/launcher/docs diff and passed all five prior blockers. Interactive Bash 5.3.20 PTY literal-Tab reproductions verified double/single-quoted and backslash-escaped explicit roots with spaces, nested review IDs, create st => story, boolean option before ID, no unsupported review --root, completion subcommand, and group/epic/no-parent kind filtering. Personally installed toolkit into a disposable project, evaluated checkout and installed enable snippets from another directory, checked matching disable lines and absent registration in fresh shells, and verified real PATH setup registers work with reachable absolute executables. Moved disposable story to review: next Tab removed review suggestion and added ordinary done suggestion. Completion left board/history hashes and startup files unchanged. docs/INSTALLATION.md covers policy and CLI gates; no invented acceptance/branch flags. python3 -m unittest discover -s tests -v: 241 passed in 174.636s; ./work --root . check: OK 27 tickets. All three checked criteria legitimately verified; epic remains WIP.

