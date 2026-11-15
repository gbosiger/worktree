---
{
  "id": "T-23428645",
  "kind": "task",
  "title": "Honor quoted equals-style roots in Bash completion",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Honor quoted equals-style roots in Bash completion

Fix final epic-review blocker R1: Bash users selecting a board through
`--root='path with spaces'` must receive that board's IDs, not those of the
current directory's board. This follow-up preserves the completed child records.

## Scope

Read E-f44b10c1's independent-review Handoff for the exact real-Bash reproduction.
Fix the generated completion script and token handling, adding a regression
using actual Bash completion tokenization rather than already-dequoted Python
arguments. Preserve separate-argument roots and shell safety: never evaluate
user input or silently fall back to another board for an explicit invalid root.

## Acceptance criteria

- [x] Actual Bash Tab completion with single-quoted, double-quoted, and escaped-space equals-style roots returns only IDs from the explicitly selected board.
- [x] Separate-argument roots, nested-board discovery, and status-refresh completion still work in checkout and installed runtimes.
- [x] Invalid explicit roots do not return IDs from an unintended ancestor board; shell data is never evaluated and completion remains read-only.

## Handoff

**Fresh independent task review PASS, 2026-11-15.** Personally inspected the
actual completer/parser, generated script, installer, diff, regression harness,
maintained verifier, full latest task Handoff and epic R1. All three selected-task
criteria are supported. This is **only T-23428645 review evidence**, not epic
acceptance; the historical implementation/review sections below are not current
next-action instructions.

`./work done T-23428645 --by agent --evidence ...` succeeded. Task is now
**implemented**, awaiting a separately authorized commit, at
`.work/wip/E-f44b10c1-improve-terminal-workflows-with-bash-completion-and-state-hi/implemented/T-23428645-honor-quoted-equals-style-roots-in-bash-completion.md`.

Review context: `/home/gbo/Projects/worktree-tickets-E-f44b10c1`,
`feature/E-f44b10c1-terminal-workflows`, base `master`. Selected task was
**review**, standalone epic E-f44b10c1 is **WIP**, both roles are `agent`, and
the ten earlier children remain done. Initial and post-suite preflight passed;
no setup blocker. Preserved the coordinator's dirty epic README/R1, epic history
and `docs/requirements/terminal.md`, verified against pre-review SHA-256 values.
No product/test/doc fix was made by this reviewer.

### Personally reproduced behavior

- Independently built fresh boards and a real installed runtime in
  `/tmp/opencode`, with a different WIP story in an existing punctuation-prefix
  board. A separate PTY driver sent actual Tab, captured raw default
  `COMP_WORDS`/`COMP_CWORD`/`COMP_WORDBREAKS`/`COMP_LINE`/`COMP_POINT`, replies
  and edited input, and never submitted the typed command.
- Repeated the previous public commands exactly in shape:
  `work --root=D/punctuation-prefix:selected review S-` and the separate-root
  equivalent, then `=selected`, `:missing` and `=missing`, in both runtimes.
  Real tokens still split at internal `:` and `=`. Existing roots insert only
  their selected board's ID; missing roots give no replies and leave input
  unchanged. No prefix/current-board fallback remains.
- The independent main matrix passed **91 actual Tabs per runtime**: both root
  forms; single/double quoting and escaped whitespace; literal quotes,
  backslashes, repeated punctuation, Unicode and shell-looking path data;
  missing/file/empty/non-board roots; repeated roots; nested-board discovery
  and existing-subdirectory ancestor discovery; specific/nonmatching prefixes;
  a cursor before trailing arguments in C and C.UTF-8. Supplementary actual
  readline probes passed literal **tab** path data and separators, plus the
  empty current prefix, in both runtimes.
- Reran the original epic review's public PTY script unchanged: separate
  double/single-quoted roots and single-quoted equals roots all insert the
  selected story, not the current board's story.
- Raw `$(touch INJECTED)`, backticks, `$BOARD` with BOARD actually set, and their
  double-quoted forms return no IDs and perform no substitution or execution.
  Quoted/escaped literal metacharacter paths select their actual board.
  Per-probe fixture byte/mode snapshots, including hidden history, are unchanged.
- Hidden `complete --cword` endpoints in both runtimes agree with generated
  completion for already quote-removed arguments, including path backslashes
  and literal quotes; no second dequoting occurs. Same-process Bash refresh
  observes an external WIP-to-review transition as `[story]`, `[]`, `[story]`
  for review-before, review-after and done-after, in both layouts.
- Inspected the durable regression's real readline input/capture, not synthetic
  green tokens. Independently ran its `root_internal` test against a read-only
  `git archive HEAD` snapshot with the new test/harness copied into that
  disposable tree: **204 failing subcases, zero errors**, covering checkout and
  its actual installed runtime. Thus it rejects the original defects rather
  than passing trivially. Current focused tests pass.

Independent probe scripts/logs:
`/tmp/opencode/T-23428645-fresh-review-probe.py`,
`/tmp/opencode/T-23428645-fresh-review-probe.log`;
saved contexts `/tmp/opencode/T-23428645-fresh-review-97xb5d7f/`.
Supplementary whitespace log:
`/tmp/opencode/T-23428645-fresh-review-whitespace.log`.
Original public-script result:
`/tmp/opencode/T-23428645-fresh-review-original-repro.json`.
Negative control:
`/tmp/opencode/T-23428645-fresh-review-negative.log`,
snapshot `/tmp/opencode/T-23428645-fresh-negative-pnhceiav/`.
These are optional diagnostics; maintained tests remain the durable reproduction.

### Fresh maintained checks

- `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -p test_completion.py -v`:
  **35 tests passed in 76.066s**;
  `/tmp/opencode/T-23428645-fresh-review-focused.log`.
- `TMPDIR=/tmp/opencode python3 tests/verify_terminal.py`: **all three PASS
  lines**, checkout, installed and maintained two-sibling guide;
  `/tmp/opencode/T-23428645-fresh-review-terminal.log`,
  artifacts `/tmp/opencode/terminal-5i9z4ape/`. Personally inspected saved raw
  contexts: **128 punctuation-root Tabs per runtime**, 64 selected-board replies
  and 64 quiet missing-root results.
- Fresh `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`:
  **329 tests passed in 442.614s**, with **1800000ms timeout**.
  Read the completed run's `Ran 329 tests` and `OK` after its completion
  notification; not an earlier, partial or interrupted run.
  `/tmp/opencode/T-23428645-fresh-review-full.log`.
- `./work --root . check`: **OK: 29 tickets**; `git diff --check`: passed.
  Post-suite preflight passed and coordinator-file SHA-256 values still match.

### Explicit nonblocking limit

Completing **inside** an ID word with a mismatching suffix after the cursor
(e.g. `work review S-abc|ffff`, where `|` denotes the cursor) still returns no
reply: generated `COMPLETION_SCRIPT` at `.work/tools/work.py:3441,3450` filters
against the whole `COMP_WORDS` word. The new raw-prefix endpoint itself returns
the prefix candidate. Confirmed in both runtime layouts and both root forms,
then independently confirmed **the same behavior on original HEAD without any
`--root`**. This is a pre-existing mid-word editing limitation, not an R1 root
selection regression or wrong-board/safety failure; no unrelated product change
is requested by this task review. The tested cursor case with later *arguments*
after the cursor works, including multibyte roots in both locales.
Details: `/tmp/opencode/T-23428645-fresh-review-midword.log` and
`/tmp/opencode/T-23428645-fresh-review-midword-baseline.log`.

Measured Python 3.14.8, Bash 5.3.20, Git 2.56.0, Linux. Older versions/other OS,
terminal startup/emulator configurations, expansion or compound/multiline command
support and latency are not certified. No workspace checkout/reset/stash/merge/
commit/push, master edits, sibling starts or completed-child reopens. Disposable
Git/install mutations stayed under `/tmp/opencode`.

Next actor: coordinator may arrange separate epic acceptance; keep E-f44b10c1 WIP
and preserve its unchecked completion criterion/R1 Handoff for that decision.
Post-acceptance board/diff checks and coordinator-file SHA-256 comparison passed.

### Historical implementation handoff

**Implementation follow-up, 2026-11-15 — ready for independent review, not
acceptance.** Fixed the root-internal word-break blocker below. Task is in
**review**; standalone epic E-f44b10c1 remains WIP, both roles remain `agent`,
and the ten earlier children remain done. Actual context:
`/home/gbo/Projects/worktree-tickets-E-f44b10c1`,
`feature/E-f44b10c1-terminal-workflows`, base `master`. Execution preflight
passed before edits; no setup blocker. Inspected inherited dirty diffs and
preserved coordinator-owned epic README/Handoff/history and
`docs/requirements/terminal.md` (SHA-256 comparison passed).

### Fix and durable reproduction

- `.work/tools/work.py`: generated Bash now slices `COMP_LINE` at `COMP_POINT`
  **inside Bash**, preserving Bash's locale-dependent indexing. Python lexes that
  literal command prefix, with quote/escape removal exactly once. Whitespace
  outside quotes separates arguments; root-internal `:`/`=` never do. The root
  parser consumes whole arguments, not ambiguous `COMP_WORDS` fragments. There
  is no `eval`, shell expansion, or execution of typed input.
- Missing/file/empty explicit roots still return no IDs; existing subdirectories
  may select their nearest ancestor board. Unsupported expansion/control syntax
  and incomplete quotes fail closed. The hidden token-level API accepts already
  quote-removed arguments; the generated function uses the raw-line API.
- `tests/test_completion.py`, `tests/bash_completion.py`: actual readline Tab
  matrix covers both runtimes, both root forms, absolute/relative paths,
  unquoted `:selected`, `=selected`, `:=:==selected`, mixed whitespace/Unicode/
  quotes/backslashes, adjacent quote fragments, and equivalent missing suffixes.
  A real WIP board at the truncated prefix detects silent fallback. Captures
  include default word breaks, raw words, raw line/cursor, replies and edited
  input; no command line is submitted. Byte/mode snapshots include histories.
- **Before the product fix**, ran:
  `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -p test_completion.py -k root_internal -v`.
  The actual-Tab regression failed with **160 failing subcases**, including
  valid/missing paths, both root forms and both runtimes. It inserted the prefix
  board's ID. Log: `/tmp/opencode/T-23428645-wordbreak-before.log`.
  This is the reviewer's public-shell reproduction, not fabricated Python tokens.
- `tests/verify_terminal.py` now maintains the same punctuation-prefix trap and
  valid/missing matrix for both runtimes, in addition to the existing quoted
  roots, nested-board discovery and state-refresh checks.
  Confirmed the maintained verifier rejects the original bug in a read-only
  `git archive HEAD` snapshot and its actual installed runtime: both fail at
  unquoted `--root .../punctuation-prefix:selected review S-`.
  Saved raw contexts/results:
  `/tmp/opencode/T-23428645-verifier-negative-eynbpjt9/`.
- Cursor regression includes trailing arguments after the cursor and a multibyte
  root, in `LC_ALL=C` and `LC_ALL=C.UTF-8`. An initial byte-offset assumption was
  falsified by real Bash; the implementation now slices in Bash rather than
  guessing its cursor units in Python.
- `docs/TERMINAL_WALKTHROUGH.md` documents the maintained coverage and literal
  shell-syntax boundary; no epic requirements or acceptance gate was weakened.

### Fresh implementation verification

- Focused completion suite: **35 tests passed in 75.153s**.
  `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -p test_completion.py -v`;
  `/tmp/opencode/T-23428645-wordbreak-focused.log`.
- `TMPDIR=/tmp/opencode python3 tests/verify_terminal.py`: **all three PASS
  lines** (checkout, installed, maintained two-sibling guide).
  `/tmp/opencode/T-23428645-wordbreak-terminal.log`;
  artifacts `/tmp/opencode/terminal-cjjmgp1q`. Inspected its saved contexts:
  **128 actual-Tab punctuation probes per runtime**, comprising 64 valid-root
  selected-board suggestions and 64 quiet missing-root results.
- Additional same-process Bash probe: keep one Bash alive, Tab on a punctuation
  root's WIP story, transition that fixture externally to review, then Tab
  `review` and `done` again. Both runtimes returned `[story]`, `[]`, `[story]`;
  per-Tab snapshots stayed unchanged and no prefix-board ID appeared.
  `/tmp/opencode/T-23428645-refresh-0pognstx/results.json`.
- Fresh full suite: **329 tests passed in 438.866s**, with an
  **1800000ms timeout**:
  `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`;
  `/tmp/opencode/T-23428645-wordbreak-full-suite.log`.
  Read the completed run's `Ran 329 tests` / `OK` after its completion
  notification; this is not an earlier or partial run.
- `./work --root . check`: **OK: 29 tickets**; `git diff --check`: passed.
  Post-suite execution preflight passed, and coordinator-owned file hashes
  remain unchanged. `./work review T-23428645` succeeded; `show` confirms the
  review path below. Board/diff checks and coordinator-file hash checks also
  passed after the transition.

Measured Python 3.14.8, Bash 5.3.20, Git 2.56.0, Linux. Older versions/other OS,
terminal-emulator/startup configurations, general Bash expansion or compound/
multiline command support, and latency remain unverified. Literal quoted/
escaped metacharacters are tested; expansions are not evaluated. No independent
review or epic acceptance is claimed. All Git/install test mutations stayed in
disposable `/tmp/opencode`; no workspace checkout/reset/stash/merge/commit/push,
master edits, sibling starts, or completed-child reopens.

Next actor: fresh authorized reviewer to inspect the actual diff and run the
public-shell matrix plus maintained checks. Implementation ends with
`./work review T-23428645`; no self-review or acceptance. Review path:
`.work/wip/E-f44b10c1-improve-terminal-workflows-with-bash-completion-and-state-hi/review/T-23428645-honor-quoted-equals-style-roots-in-bash-completion.md`.
Keep the epic WIP and preserve its independent-review R1 Handoff.

### Previous independent review (historical finding; follow-up above)

**Fresh independent review FAIL, 2026-11-15.** The original quoted equals-root
reproduction now passes, but ordinary unquoted punctuation in an explicit root
still selects an unintended board, including for nonexistent roots. Criteria
two and three are unchecked; no product fix or acceptance was made.

Actual context: `/home/gbo/Projects/worktree-tickets-E-f44b10c1`,
`feature/E-f44b10c1-terminal-workflows`, base `master`. Preflight passed before
review, before review edits, and after full-suite completion. Both roles remain `agent`;
standalone epic E-f44b10c1 remains WIP and all ten earlier children remain done.
No branch/setup blocker. Preserve the coordinator's dirty epic README/Handoff,
epic history and `docs/requirements/terminal.md`; this review does not clear the
epic finding or accept the epic. Ran `./work start T-23428645` successfully:
task is now **WIP**, at
`.work/wip/E-f44b10c1-improve-terminal-workflows-with-bash-completion-and-state-hi/wip/T-23428645-honor-quoted-equals-style-roots-in-bash-completion.md`.

### R1 follow-up — root-internal word breaks select the prefix board (blocking)

Locations: `.work/tools/work.py:3191-3209` consumes only one root-value token
after an optional `=`, while `COMPLETION_SCRIPT` at lines 3413-3419 forwards raw
`COMP_WORDS`. The `is_dir()` guard at lines 3318-3324 consequently checks the
truncated prefix, not the actual explicitly supplied root.

Real Bash/readline reproduction with default `COMP_WORDBREAKS`, including
both `=` and `:`:

1. Under a disposable directory `D` without spaces, initialize board
   `D/punctuation-prefix` and sibling boards `D/punctuation-prefix:selected`
   and `D/punctuation-prefix=selected`. Give each a distinct WIP story.
   Leave `D/punctuation-prefix:missing` and `D/punctuation-prefix=missing`
   nonexistent. Use `D/punctuation-prefix` as the current directory.
2. Source the actual generated completion script, then type (do not execute)
   `work --root=D/punctuation-prefix:selected review S-` and press Tab.
   Bash supplies `work`, `--root`, `=`, `D/punctuation-prefix`, `:`,
   `selected`, `review`, `S-` (`COMP_CWORD=7`).
3. **Observed:** the checkout and a real installed `.workkit/work` both insert
   prefix/current-board **S-44fd61e9**, not selected-board **S-b9d43c5e**.
   The root containing `=selected` similarly inserts S-44fd61e9 instead of
   **S-7491a190**. Both `--root PATH` and `--root=PATH` fail.
4. Change the suffix to `:missing` or `=missing`. Completion still inserts
   S-44fd61e9 in both runtimes and both root forms. Ordinary CLI `show` with
   those explicit nonexistent roots correctly refuses with
   `No .work directory found`. The completion directory guard has not prevented
   wrong-board results.

**Expected:** honor the complete valid explicit path (colon and equals are
ordinary shell-safe argument characters), or return no IDs for a nonexistent
explicit path. Never reinterpret a path prefix as the selected root. This uses
no shell expansion, substitution or executable input. Quoting or escaping
punctuation is a workaround, not a reason to accept wrong-board fallback.

The new regression is genuinely real readline, but
`tests/test_completion.py:310-319` quotes or escapes every punctuation character;
its invalid cases at lines 334-338 do the same. The maintained verifier also
quotes/escapes its path fixtures. Thus neither exercises unquoted root-internal
`COMP_WORDBREAKS`. Add durable actual-Tab cases for these valid and nonexistent
paths in checkout and installed runtimes; do not just fabricate Python tokens
or narrow the advertised root syntax to hide the defect.

Diagnostic reproduction:
`python3 /tmp/opencode/T-23428645-unquoted-punctuation.py` was run once to create
the fixtures (not idempotent); its saved real-token results are
`/tmp/opencode/T-23428645-independent-3yobww10/unquoted-punctuation.json`.
`python3 /tmp/opencode/T-23428645-invalid-punctuation.py` reproduces the
nonexistent-root case using those fixtures and records
`invalid-punctuation.json` in that directory. The steps above are the lasting
reproduction; temporary paths/IDs are not required.

### Fresh independent verification

- Inspected the actual runtime/test/doc diff, full new PTY harness, task and epic
  R1 Handoff, not implementer assertions or checked boxes.
- Reproduced original HEAD's single-quoted equals-root bug using a read-only
  `git archive HEAD` snapshot in `/tmp/opencode`: original inserted current-board
  S-0f24229c; fixed checkout and installed runtime inserted selected-board
  S-68f830a8. Single/double quotes, escaped spaces, adjacent quote fragments,
  quoted/escaped punctuation, plain absolute/relative paths, both root forms,
  nearest nested board, and same-process state refresh pass. Missing/file/empty/
  existing-non-board roots without unquoted internal word breaks return no IDs.
  Byte/mode snapshots, including histories, are unchanged by completion.
  No typed command/path data was evaluated or executed.
- Ran the new maintained regression against original HEAD: both runtime subtests
  fail. Additionally removed **only** the split-`=` handling from a disposable
  copy of the fixed runtime: both maintained subtests fail at actual equals-root
  tokens, proving coverage of the original R1 rather than only another parser
  defect. Artifacts: `original-regression.log`, `equals-only-mutant.log` and
  `results.json` in `/tmp/opencode/T-23428645-independent-3yobww10`.
- `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -p test_completion.py -v`:
  **32 tests passed in 50.976s**;
  `/tmp/opencode/T-23428645-independent-focused.log`.
- `TMPDIR=/tmp/opencode python3 tests/verify_terminal.py`: **all three PASS
  lines** (checkout, installed, maintained two-sibling guide);
  `/tmp/opencode/T-23428645-independent-terminal.log`;
  artifacts `/tmp/opencode/terminal-nayc4iy2`.
- Fresh `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`:
  **326 tests passed in 868.967s**, with a **1800000ms timeout**.
  Read the completed run's `Ran 326 tests` / `OK` after its completion
  notification. This green suite does not cover the blocking unquoted
  root-internal word-break cases reproduced above. Log:
  `/tmp/opencode/T-23428645-independent-full-suite.log`.
- `./work --root . check`: **OK: 29 tickets** before and after return to WIP.
  `git diff --check`: **passed** before and after review edits.
  SHA-256 comparison confirms the coordinator's epic README/history and
  `docs/requirements/terminal.md` are unchanged.

Measured: Python 3.14.8, Bash 5.3.20, Git 2.56.0, Linux. Older versions/other OS,
terminal-emulator/startup configuration, expansion support and latency remain
unverified; no broader epic acceptance is claimed. Git/install probes stayed in
disposable `/tmp/opencode`; no workspace checkout/reset/stash/merge/commit/push,
master edits, sibling starts or completed-child reopens.

Next actor: implementer to fix root-internal Bash word-break handling and extend
the durable regression, then hand back to a fresh authorized reviewer. Keep the
epic WIP. This independent review makes no product fix and does not accept work.


## Acceptance record

2026-11-15T11:41:06+00:00 — agent: Fresh independent review: original public PTY repro and 182 independent actual-Tab probes pass in checkout/installed runtimes; invalid roots never fall back, no typed substitutions execute, byte/mode snapshots unchanged, nested discovery and same-process refresh pass. Maintained completion suite: 35 passed (76.066s); durable terminal verifier: all three PASS; fresh full suite: 329 passed (442.614s), 1800000ms timeout. Original-HEAD negative control: 204 expected failing subcases, zero errors. Board/diff checks pass. Detailed evidence and explicit pre-existing midword limitation recorded in this task Handoff. Selected-task acceptance only; E-f44b10c1 remains WIP.
