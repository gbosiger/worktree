# Terminal workflow verification

This is a disposable maintainer lab for the **current** CLI, not authorization to
accept real work. Use the [installation/completion contract](INSTALLATION.md#bash-completion-opt-in),
[acceptance gate](LIFECYCLE.md#acceptance-gate),
[branch setup policy](GIT.md#branch-setup-on-start), and
[sidecar format](FORMAT.md#ticket-state-history) for detailed rules.

## Reproduce

From a full-history toolkit checkout (Python 3.10+, Bash 4.2+, Unix PTYs, and Git
with `init -b`, i.e. 2.28+ for this lab):

```sh
python3 tests/verify_terminal.py
python3 -m unittest discover -s tests -v
./work --root . check
git diff --check
```

The verifier is a **development artifact in the toolkit's `tests/` directory**,
not part of the installed runtime. It creates a fresh `/tmp/opencode/terminal-*`
directory and prints its path. It uses the checkout's executable on one disposable
board and performs a real `work install` into another project, then uses that
project's pinned `.workkit/work`. It makes local fixture commits/branches/merges
only in disposable repositories, with isolated Git configuration and HOME; no
checkout, staging, configuration, publication, or branch edits in the toolkit.
Synthetic checked criteria and `lab-reviewer` evidence test mechanics only; they
are not an independent project review or an agent self-acceptance mechanism.

Expected output is three `PASS` lines: checkout, installed, and the maintained
two-sibling guide. A failed assertion or CLI command exits nonzero and retains
the lab for inspection. Each mode's `commands.jsonl` records cwd, argument arrays,
exit codes, stdout and stderr (including expected refusals). Its
`before-archive.txt`, `archived.txt`, and `reopened.txt` contain actual explicit
history output. These are optional diagnostics: the maintained script and
`tests/test_terminal_walkthrough.py` are the durable reproduction, not a particular
temporary transcript. The three walkthrough tests also run in ordinary discovery.

## What the lab exercises

| Area | Commands and asserted outcome |
| --- | --- |
| Opt-in shell setup | `setup --completion` and `setup --disable-completion` print matching enable/remove instructions, without editing startup files. Evaluate the actual enable line in a fresh Bash from an unrelated directory; `complete -p` finds the intended command. A fresh shell without the line has no registration. Real `setup --bin-dir` plus PATH invocation registers `work`, in both layouts. |
| Completion refresh | Generate `completion work` and send actual Tab through Bash readline in a PTY: nested `start S-` suggests backlog; after ordinary `start`, `review S-` suggests WIP; after `review`, it disappears there and appears in `done S-`. `start` returns review to WIP without a Git switch. |
| Root selection and safety | A nested board shadows its ancestor. Real readline with default `COMP_WORDBREAKS` checks both `--root PATH` and `--root=PATH`: unquoted internal `:`/`=`, repeated punctuation, relative/absolute paths, single/double/adjacent quotes, escaped whitespace and mixed punctuation. Valid paths select only their own board; missing punctuation suffixes must not select an existing prefix board. The generated function slices `COMP_LINE` at `COMP_POINT` in Bash's locale, then lexes literal arguments without expansion; it does not reconstruct paths from ambiguous `COMP_WORDS` fragments. Repeated roots use the last value. Nonexistent paths, files, empty roots, and roots outside any board return no IDs. An existing subdirectory can select its ancestor board. `--root` **after** a subcommand is not supported by the CLI. |
| Ordinary acceptance | `start`, `review`, return with `start`, then `review` and `done --by lab-reviewer --evidence TEXT` produce review → implemented with evidence. Ordinary `done` on WIP refuses. |
| Explicit WIP shortcut | `done ID --from-wip --by lab-reviewer --evidence TEXT --dry-run` writes nothing. Real CLI stdin is a PTY: wrong answer, empty answer and Ctrl-D decline without changes; the exact ID confirms, retaining evidence and an actual WIP → implemented event. Non-TTY stdin refuses promptly, not silently confirming. Ordinary `done` completion excludes WIP; `done --from-wip` includes the eligible task. |
| Read-only/preview behavior | Byte/mode snapshots include hidden sidecars and Git files. Completion, `show`, `history`, `list --all`, `check`, acceptance refusals, and branch/start/commit/merge/reopen previews leave the snapshots unchanged. |
| Archive and restoration | Stage sidecars with the board; `commit EPIC` retains done records. Final `merge EPIC` archives them. Clone **only `main`**, without feature refs, using `--single-branch --branch main --no-local`. Explicit `history` works before and after `reopen STORY`; saved timestamps/rows are exact prefixes, the selected story becomes backlog, its ancestor becomes WIP, and its sibling remains archived/done. Default `show` includes acceptance evidence but no transition log. |
| Group and sibling setup | Preview/start a group with `--setup-branch`. Start Alpha on a new branch based on that WIP group; integrate it, then start Beta on its distinct existing branch with a marker commit. Beta's tip is preserved, never reset to the group base. Each start leaves the sibling's current state and the group's history unchanged. |
| Worktree conflict and recovery | Temporarily occupy Beta's branch in another clean worktree: setup refuses with “already checked out” and leaves the board unchanged. Explicitly remove **only that clean disposable worktree**, without force, then retry successfully. In real work, use the existing directory instead if it has an owner or work to preserve. |
| Integration and short cleanup | Independently assert standalone epic **and final group** cleanup is exactly `chore: archive completed container [ID]`, one line naming only the container. The preceding integration commit retains `## Completed tickets` and every completed ID. Epic-to-group integration retains done trees and leaves the group WIP until explicitly accepted. |

For genuinely parallel sibling worktrees, the verifier extracts and runs the five
Bash blocks from the maintained
[two-sibling worktree guide](GIT.md#two-sibling-epics-in-separate-worktrees).
That guide covers clean target reuse, two separate epic checkouts from the same
WIP-group snapshot, independent branch-local states, retained integration and
ancestry checks. It deliberately stops with the group WIP. The additional branch
lab above verifies the `--setup-branch` shortcut and final group cleanup; it does
not replace the parallel-worktree ownership guide or silently turn setup into
worktree creation.

### Inspecting history

Use `work history ID` explicitly, not `show`, to read the log. Current files are
tracked `.history/.ID.history` sidecars: each container owns its own log; leaves
use their epic's `.history/`, regardless of leaf status folder. They contain six
tab-separated fields (including empty fields), not the old inline Markdown log.
Do not ignore them or stage only Markdown.

One successful checkout run produced the following tail rows; `<TAB>` below
only makes the actual TSV separators visible:

```text
2026-11-14T23:22:29.682Z<TAB>v2<TAB>committed<TAB>implemented<TAB>done<TAB>
2026-11-14T23:22:30.320Z<TAB>v2<TAB>archived<TAB>done<TAB><TAB>
2026-11-14T23:22:31.303Z<TAB>v2<TAB>reopened<TAB>done<TAB>backlog<TAB>
```

Before archive, the first row ended the log; explicit archived history in the
base-only clone added the second; after reopen it added the third. The preceding
creation/start/review/return/review/acceptance rows and all original timestamp
bytes remained unchanged. Row order, not clock sorting, is authoritative.
Legacy inline logs, missing history and divergent histories follow the
[format/compatibility rules](FORMAT.md#lossless-legacy-compatibility); never
manufacture old dates or truncate target history to force a merge.

## Supported, measured, and still manual

The product supports Python 3.10+ and Bash 4.2+. This integrated lab was actually
run with **Python 3.14.8, Bash 5.3.20, Git 2.56.0 on Linux**; it does not certify
every older version, another OS, or another shell. The root-selection and refresh
checks send Tab through real Bash readline, recording `COMP_WORDS`, `COMP_CWORD`,
`COMP_WORDBREAKS`, `COMP_LINE`, `COMP_POINT`, replies and the edited line without
executing that line. Other option-level checks supply literal argument arrays
quoted into a command line. The focused `test_completion.py` regression also
checks a cursor before trailing arguments with multibyte paths in C and UTF-8
locales. Shell expansions (variables, substitutions, globs, braces, tilde), control
operators, comments and incomplete quotes are deliberately not completed: they
quietly return no IDs rather than evaluate data or guess another board. Quote or
escape metacharacters to select paths containing them literally.
These PTY checks do not certify a particular terminal emulator or startup config.
Do not enable completion or edit your real startup files to run the lab.
To disable immediately in a current shell use `complete -r work` (substitute
`./work` or `./.workkit/work` for that registration); remove the printed enable
line for future shells. `--disable-completion` only prints instructions.

The integrated lab demonstrates ordinary recovery from a worktree conflict, not
power-loss recovery or forced filesystem/Git failure. Focused suite coverage in
`test_setup_branch.py`, `test_from_wip.py`, `test_history.py`, `test_retained.py`,
`test_release.py`, and `test_cleanup.py` covers injected write/switch failures,
changed tickets during prompting, reviewer/evidence/dependency gates, legacy
migration, divergent logs, rollback and journal recovery. Real signing agents,
custom hooks, concurrent editors, interrupted storage, shallow/missing objects,
and actual terminal cancellation signals still need environment-specific checks.
There is no automated history reconciliation, remote fetch, implicit stash,
worktree creation by `--setup-branch`, ref reset/deletion, or publication.
After a partial setup failure, inspect HEAD, refs, board and history using the
reported [safe recovery guidance](GIT.md#branch-setup-on-start); do not assume
Git was rolled back. The lab does not benchmark the <200 ms completion target.

## Module-layout decision

**Keep the single runtime module.** No launcher, installer or import locations
moved. The [measured assessment and code map](MODULE_LAYOUT.md) compare focused
reading bytes/lines, shared context, hypothetical imports and file crossings.
In particular, moving 116 history-codec lines would still leave 1,077 lines of
the measured preservation policy in the command module and add interfaces. The
checkout and actual installed launcher runs here verify the selected unchanged
layout, not an unimplemented alternative split.

## Verification record (T-6bab2842)

- `python3 tests/verify_terminal.py`: checkout, actual installed project, and
  maintained sibling-worktree guide all PASS.
- `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`:
  **325 passed in 271.228s**, with a 360000 ms command timeout, including the
  three integrated walkthrough tests.
- `./work --root . check`: **OK: 28 tickets**.
- `git diff --check`, Python compilation, generated/driver Bash syntax,
  17 touched-doc relative links/anchors, new-file whitespace, and all assertions
  in the maintained module-layout measurement: pass.

These are implementation checks, not independent acceptance of the task or epic.
The ticket's Handoff records branch context, optional diagnostic locations, and
the next reviewer action; reproduce with the maintained commands above.
