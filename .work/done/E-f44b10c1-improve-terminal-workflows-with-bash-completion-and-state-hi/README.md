---
{
  "id": "E-f44b10c1",
  "kind": "epic",
  "title": "Find, start, and track tickets from the terminal",
  "status": "done",
  "parent": null,
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": "feature/E-f44b10c1-terminal-workflows",
  "base_branch": "master"
}
---
# Find, start, and track tickets from the terminal

A terminal user currently looks up ticket IDs, reconstructs state changes, and sets up epic branches in separate steps. They want relevant suggestions at the prompt, explicit access to timestamped history without growing ordinary ticket reads, and a way to request branch setup when starting work.

## Scope and delivery

Bash completion, timestamped transition recording, and the two opt-in actions (branch setup on start and confirmed acceptance of eligible WIP) are delivered together in the [terminal walkthrough](../../../docs/TERMINAL_WALKTHROUGH.md). Default ticket reads exclude transition logs; `work history ID` explicitly reads tracked per-ticket sidecars. The sidecar correction supersedes the earlier inline-history design, not its preservation guarantees; see the [current format and lossless compatibility policy](../../../docs/FORMAT.md#ticket-state-history). A timeline viewer and support for additional shells remain outside this epic.

Concurrent epic work is covered by the executable [two-sibling worktree guide](../../../docs/GIT.md#two-sibling-epics-in-separate-worktrees), separately from opt-in branch setup. Final-base cleanup uses a short container-only message while its preceding integration commit retains the complete ticket list.

The measured [module-layout decision](../../../docs/MODULE_LAYOUT.md) keeps the single runtime module; no launcher, installer, or import locations moved.

## Acceptance criteria

- [x] Bash offers relevant IDs from the selected board, respects nested/explicit roots, and refreshes suggestions after state changes.
- [x] Default ticket reads exclude transition logs while retaining current state and acceptance evidence; explicit `work history ID` shows timestamped sidecar events preserved through archive and reopen.
- [x] A maintainer can request branch setup when starting an epic or group and see the container move to WIP on the intended branch, preserving existing branch tips and sibling state.
- [x] An assigned reviewer can explicitly confirm acceptance of an eligible WIP ticket and see it move directly to implemented; declines and noninteractive refusals leave it unchanged.
- [x] Standalone-epic and final-group cleanup messages are exactly one line, `chore: archive completed container [ID]`, naming only the container; the preceding integration commit retains the completed-ticket list.

Requirements: [Verification](../../../docs/requirements/terminal.md#verification).

## Handoff

**Fresh final independent epic review PASS, 2026-11-15, after 6d291bf.**
R1 is personally verified closed; no remaining blocking finding. All five
criteria are supported, including actual public Bash validation before checking
the completion criterion. All **eleven children are done**, including T-23428645.
This is a standalone epic, with no ancestor; both roles remain `agent`.

Context: `/home/gbo/Projects/worktree-tickets-E-f44b10c1`,
`feature/E-f44b10c1-terminal-workflows`, base `master`. Initial and post-suite
preflight passed. The initial transient lock from concurrent read commands
disappeared normally; nothing was removed or recovered. Compared the moved tree
against HEAD: only the epic README/history differed; all child bytes were
preserved. Inspected the meaningful aggregate diff against `master`, current
requirements, walkthrough, runtime, tests and docs, not just child summaries.

### Personally verified evidence

- Independent PTY driver: **102 actual Tabs** across checkout and real installed
  runtimes. Single/double-quoted and escaped-space roots work with both
  `--root PATH` and `--root=PATH`; unquoted internal `:`/`=` and repeated
  punctuation select only the requested board. Missing/file/empty roots never
  fall back to the current/prefix board. Nested discovery, repeated roots,
  existing-subdirectory discovery and same-shell WIP → review refresh pass.
  Captured raw Bash tokens, replies and edited input without submitting commands;
  shell substitutions did not execute and fixture bytes/modes stayed unchanged.
  Script/log: `/tmp/opencode/E-f44b10c1-final-E-probe.py`,
  `/tmp/opencode/E-f44b10c1-final-E-probe.log`;
  contexts: `/tmp/opencode/epic-final-E-g5677dpp/results.json`.
- Negative controls on a read-only `git archive 6d291bf^` snapshot: that same
  independent driver reproduces the original quoted equals-root wrong-board ID.
  The maintained root-internal readline regression rejects both old runtime
  layouts with **204 expected failing subcases, zero errors**.
  Logs: `/tmp/opencode/E-f44b10c1-final-E-negative.log`,
  `/tmp/opencode/E-f44b10c1-final-E-negative-durable.log`.
- `python3 tests/verify_terminal.py`: **all three PASS lines**, checkout,
  installed and maintained two-sibling worktree guide.
  `/tmp/opencode/E-f44b10c1-final-E-terminal.log`;
  artifacts: `/tmp/opencode/terminal-ym_uwwip`.
  Personally inspected its 147 real Tabs per runtime (128 punctuation probes:
  64 selected-board replies and 64 quiet missing-root results), exact history
  prefixes **7 → 8 → 9 rows**, and all four standalone-epic/final-group cleanup
  messages with their preceding complete integration lists.
- `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -p test_completion.py -v`:
  **35 passed in 75.355s**; `/tmp/opencode/E-f44b10c1-final-E-focused.log`.
- Fresh `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`:
  **329 passed in 440.355s**, **1800000ms timeout**. Read the completed run's
  `Ran 329 tests` and `OK` after notification, not an earlier/partial run.
  `/tmp/opencode/E-f44b10c1-final-E-full.log`.
- `./work --root . check`: **OK: 29 tickets**; `git diff --check` and
  `git diff --check master`: pass. Python/generated Bash syntax and 49 touched
  public-doc relative link destinations pass. Reproduced the module measurement
  at its explicitly documented **b777eed** snapshot: 3,627 lines / 182,658 bytes;
  preservation remains 1,193 lines, 1,077 in orchestration after a hypothetical
  split. The measured keep-module decision is supported, not a new split claim.

Aggregate risk review confirms separate tracked sidecars and explicit history,
bounded default ticket context, lossless legacy envelopes/CRLF, owned ancillary
paths, target-history divergence refusal, base-only archive/reopen and unchanged
descendant/sibling logs. Verified opt-in setup versus plain start, existing-tip,
group/sibling, worktree and partial-failure safeguards; exact-ID WIP confirmation,
declines/non-TTY refusal and post-prompt revalidation; container-only cleanup
without losing integration lists. The executable parallel guide remains distinct
from setup in one worktree. No criterion or preservation requirement was weakened.

Limits: Python 3.14.8, Bash 5.3.20, Git 2.56.0, Linux were exercised. Older
versions/other platforms, latency target, terminal startup/emulator variations,
actual cancellation signals, real signing/custom hooks/concurrent editors and
power-loss/storage certification remain unverified/manual. Injected failures are
not power-loss certification. Shell expansions/compound syntax are not supported;
the documented pre-existing mismatching suffix **inside** an ID word remains a
nonblocking cursor limitation, not full readline support or an R1 regression.

Review authorizes normal `work done E-f44b10c1 --by agent --evidence ...`
acceptance into **implemented**, not committed done. Next actor: coordinator/
maintainer for a separately authorized ticket commit. No product fix, workspace
checkout/reset/stash/merge/commit/push, master-checkout edit, sibling change or
child reopen was made. All Git demos stayed in disposable `/tmp/opencode`
repositories; no integration or publication is authorized by this review.


## Acceptance record

2026-11-15T11:54:13+00:00 — agent: Fresh final independent epic review PASS after 6d291bf: personally verified R1 with 102 independent real Bash Tabs across checkout/installed runtimes, safe invalid-root refusal, nested selection and same-shell refresh; pre-fix negative controls reproduce wrong-board completion and 204 expected durable-regression failures. All eleven children done. Durable terminal verifier: all three PASS; focused completion: 35 passed (75.355s); fresh full TMPDIR=/tmp/opencode unittest discovery: 329 passed (440.355s), 1800000ms timeout. Aggregate review confirms sidecar/lossless history, base-only reopen, setup and WIP-acceptance safeguards, exact cleanup/full integration lists, practical parallel guide and measured keep-module decision. Board/diff checks pass; honest platform/latency/manual/power-loss and pre-existing midword limits recorded in Handoff. No commit, integration or publication.
