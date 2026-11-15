---
{
  "id": "T-6bab2842",
  "kind": "task",
  "title": "Test and document the terminal workflows",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [
    "S-5299cba3",
    "S-56c90e4f",
    "T-10e609cd",
    "S-8ce9abfb",
    "S-c382b0f8",
    "S-a0efd326"
  ],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Test and document the terminal workflows

Give maintainers a repeatable terminal walkthrough covering completion, history, and the two lifecycle shortcuts.

## Scope

Use disposable boards in a toolkit checkout and an installed project. Collect a repeatable Bash walkthrough, sample history before and after reopen, and a grouped branch setup example. Show where the normal lifecycle path differs from each opt-in and which cases still need manual verification.

## Acceptance criteria

- [x] The walkthrough shows suggestions changing after a move and history surviving archive and reopen.
- [x] Examples cover ordinary starts, group and epic branch setup, and confirmed or declined WIP acceptance.
- [x] Record checks, limitations, and the module-layout decision for review.

Requirements: [Verification](../../../../docs/requirements/terminal.md#verification).

## Handoff

**Fresh independent review PASS.** All three acceptance criteria were personally
verified; no blocking findings. Only T-6bab2842 is accepted into implemented by
the acceptance record below. E-f44b10c1 remains WIP and is not accepted.

Context:
`feature/E-f44b10c1-terminal-workflows` (base `master`), worktree
`/home/gbo/Projects/worktree-tickets-E-f44b10c1`; both roles remain agent/agent.
All six explicit prerequisites are done. Read their actual tickets, the ancestor
intent, requirements, lifecycle/Git rules, tracked diff and complete new
walkthrough/verifier/discovery tests. Initial parallel board reads coincided with
a transient lock; it disappeared without intervention. Serial preflights passed,
including immediately before review edits. Existing dirty deliverables and task
move/sidecar were preserved; no implementation fixes were made.

### Independent reviewer evidence

- `python3 tests/verify_terminal.py`: all three PASS lines. Personally reran
  checkout and actual installed-project workflows plus the extracted maintained
  sibling-worktree guide. Log:
  `/tmp/opencode/T-6bab2842-independent-verifier.log`; retained fixture:
  `/tmp/opencode/terminal-0c6rmhfp`.
- Audited the verifier's actual public-launcher, installer, PTY and generated-Bash
  calls, snapshots, assertions and command transcripts. Completion refresh,
  ordinary start/review return, WIP refusal/decline/empty/EOF/exact-ID confirmation,
  group/two-sibling setup, existing-tip preservation and occupied-worktree
  refusal/retry are exercised, not inferred from documentation or checked boxes.
- Inspected raw saved histories: exact seven-row pre-archive prefix, eighth
  archive row, ninth reopen row with original timestamp/TSV bytes unchanged.
  Base-only clones contain no feature refs. Both standalone-epic and final-group
  cleanup assertions require the exact one-line container-only subject and full
  completed-ticket lists on the preceding integration commit.
- Supplemental reviewer probe in both base-only clones: four additional public
  start/review cycles preserve exact prose, Handoff, unknown JSON metadata and
  visible historical acceptance evidence. Default `show` stays bounded and
  contains no transition log. Live and archived `show`/`history`, list, check and
  generated completion leave full byte/mode snapshots unchanged. The installed
  launcher/runtime bytes equal the reviewed checkout's files.
- Independently inspected the maintained guide's real final repository: group
  WIP; both epic trees retained done; each history contains creation through
  commit, no archive event; two two-parent integrations prove both epic
  ancestries; group checkout clean on `group/demo`. Supplemental probe:
  `/tmp/opencode/T-6bab2842-independent-audit.py`, final passing log
  `/tmp/opencode/T-6bab2842-independent-audit.log`. Its initial log-traversal
  assumption was corrected to `git log --merges`; no product defect was involved.
- `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`:
  **325 passed in 271.714s**, command timeout configured **600000ms**.
  All three walkthrough discovery tests passed. Full log:
  `/tmp/opencode/T-6bab2842-independent-unittest.log`.
- Personally checked all 17 touched-doc local links/anchors, canonical relative
  skill/command links, Python compilation, new-source whitespace/final newlines,
  maintained-guide/completion-driver/generated-completion `bash -n`.
  `git diff --check` passed; `./work --root . check` returned **OK: 28 tickets**.
- Re-executed the maintained module-layout measurement: every assertion passes,
  including preservation 1,193 lines/68,256 bytes split into orchestration
  1,077/62,909 and hypothetical codec 116/5,347. The documented keep-module
  decision and actual installed/checkout verification agree.

Limits were checked rather than silently claimed as validation: this lab uses
Python 3.14.8/Bash 5.3.20/Git 2.56.0 on Linux, supplied completion tokens rather
than physical Tab, and ordinary worktree-conflict recovery rather than power-loss
simulation. Older-version/other-platform matrices, completion latency, signing/
custom hooks/concurrent editors/storage certification and actual cancellation
signals remain explicitly scoped manual/environment checks. Existing focused
regressions cover injected failures, journals and bounded/default-context reads;
the full suite passed. No unsupported validation claim or acceptance blocker found.

### Retained implementation checks

The following records the prior implementation run, not substitutes for the
independent evidence above.

Durable artifacts:

- `docs/TERMINAL_WALKTHROUGH.md`: current supported workflow, reproducible lab,
  observed history sample, explicit implemented/manual boundaries, short cleanup
  messages and the linked measured keep-single-module decision.
- `tests/verify_terminal.py`: public-launcher lab, actual installer, real PTY
  direct acceptance/decline/empty/Ctrl-D, generated Bash completion, nested and
  quoted roots, byte/mode snapshots, base-only clone archive/reopen, group/two
  sibling setup and conflict recovery, epic/group cleanup assertions. Extracts
  and executes the maintained GIT.md sibling guide rather than copying it.
- `tests/test_terminal_walkthrough.py`: three discovery tests run those paths.
- `docs/INSTALLATION.md`, `CONTRIBUTING.md`, `docs/requirements/terminal.md`:
  discoverability and explicit disable-completion instruction semantics.

Actual checks:

- `python3 tests/verify_terminal.py`: all three PASS lines, final standalone
  run `/tmp/opencode/terminal-i5gt6da6` (checkout, installed, maintained guide).
  Each mode retains `commands.jsonl` and actual before/archive/reopen TSV.
  Earlier successful sample used by the doc: `/tmp/opencode/terminal-b2c0k6va`.
  Reproduction does not depend on keeping either directory.
- Python 3.14.8, Bash 5.3.20, Git 2.56.0 on Linux. The product supports Python
  3.10+/Bash 4.2+; this lab's `git init -b` needs Git 2.28+.
- All 17 local links/anchors in touched maintained docs resolve; Python
  compilation and Bash driver/generated-script `bash -n` pass. New-file
  whitespace/final-newline checks and `git diff --check` pass.
- Re-executed MODULE_LAYOUT.md's maintained AST measurement: all assertions
  pass (runtime 3,627 lines/182,658 bytes; preservation 1,193/68,256, of which
  1,077/62,909 would remain in work.py and 116/5,347 move to a codec).
- `./work --root . check`: OK: 28 tickets.
- Full `TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`:
  **325 passed in 271.228s**, with a 360000 ms command timeout. All three new
  walkthrough discovery tests passed. No product runtime code changed.

Criteria evidence: suggestion-refresh and byte-preserving base-only
archive/reopen assertions support criterion 1; the two public-launcher labs,
PTY decline/empty/EOF/confirmation and group/two-sibling setup/conflict recovery
support criterion 2; the maintained walkthrough's verification record, explicit
gaps and linked/re-executed layout assessment support criterion 3. Checking these
items records implementation evidence, not an independent review or acceptance.

Gaps are explicit in the walkthrough: completion uses actual Bash functions with
supplied COMP_WORDS, not literal readline Tab; no older-version/other-OS matrix,
completion latency benchmark, real signing/custom-hook/storage/concurrent-editor
certification, or automatic history reconciliation. Focused existing tests
exercise injected failures and journal recovery; the new integrated lab exercises
ordinary worktree-conflict recovery, not power-loss simulation. No product defect
was found; early verifier iterations corrected only fixture assumptions (TSV,
archive-only siblings, registration names, and ancestor-root discovery).

Next actor: coordinating maintainer/session for separately authorized Git work
or remaining epic sequencing. Resolve the current implemented path with
`./work show T-6bab2842`. No epic acceptance, sibling transition, actual-workspace
checkout/reset/stash/merge/commit/push or master-worktree edit was performed.
All Git/install/worktree scenarios remained in disposable `/tmp/opencode`
repositories. Temporary evidence is diagnostic only; the maintained verifier
and discovery tests remain the durable reproduction.


## Acceptance record

2026-11-14T23:40:28+00:00 — agent: Fresh independent review PASS: inspected actual docs/verifier/discovery-test changes, ancestor intent and all prerequisites. Durable public-CLI lab passed checkout, actual installed project and extracted sibling guide; independent artifact audit verified exact base-only history prefixes/archive/reopen, bounded default context and preserved prose/Handoff/metadata/evidence, read-only byte/mode snapshots, retained done siblings and WIP group with two-parent ancestry. Both epic/group cleanup and full integration lists asserted. Full unittest discovery 325 passed in 271.714s with 600000ms configured timeout; board check OK 28; git diff --check, 17 local links/anchors, canonical links, Python/Bash syntax and module-layout measurement passed. Supported-version/physical-Tab/latency/environment gaps are explicitly documented, not claimed validated. Logs and precise evidence in Handoff. No blocking findings; epic remains WIP; no workspace Git mutations.
