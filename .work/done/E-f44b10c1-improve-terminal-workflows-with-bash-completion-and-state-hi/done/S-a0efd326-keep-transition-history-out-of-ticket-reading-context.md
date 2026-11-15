---
{
  "id": "S-a0efd326",
  "kind": "story",
  "title": "Keep transition history out of ticket reading context",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Keep transition history out of ticket reading context

An agent implementing a ticket needs its current state, acceptance criteria, and
handoff, not the full transition log. Inline history grows with every review
cycle and consumes context without helping the next implementation decision.

## Behavior

Keep transition events in separate tracked files, not the ticket Markdown.
The user's proposed layout is `.history/.<ticket-id>.history` beside the epic's
README, with compact machine-parseable timestamp/from/to records such as
`<timestamp>.wip.review`. Settle the exact delimiter, versioning, and placement
for epic/group records before implementation; a timestamp containing dots must
not make parsing ambiguous. Line order must still handle tied/backward clocks.

Ordinary ticket reads and default `work show` output must not include the
event log. Reading history is explicit and optional. Acceptance evidence and
current handoffs remain in the ticket and must not be hidden with the log.

This supersedes the inline-history storage decision in T-f7d4aef3 and
S-56c90e4f, not their actual-transition, rollback, or preservation guarantees.
Document the incompatible draft-format change and a safe policy for existing
inline logs. No invented timestamps or silently discarded history.

## Acceptance criteria

- [x] After repeated transitions, ticket Markdown and default ticket reads contain no transition log; current state, acceptance evidence, and handoff remain available.
- [x] Explicit history access returns ordered, parseable events with timestamps and old/new states from the documented sidecar layout.
- [x] Sidecars preserve events through container moves, commit, final integration/archive, and reopen; dry runs, refusals, rollback, and recovery invent no events.
- [x] Existing inline histories are preserved by a documented compatibility or migration policy, including unknown/malformed entries.
- [x] Divergent sidecar history is preserved or explicitly refused during merging, never silently overwritten.

Verification: exercise all four ticket kinds, unchanged descendants, a fresh
base-only clone after cleanup, quoted paths, and target-only history divergence.
Check that archive/commit ancillary-file validation recognizes the new tracked
files without weakening checks for unrelated files.

## Handoff

**Fresh independent review PASS, 2026-11-14.** No blocking findings.
All five criteria were independently verified, not inferred from their checkmarks
or the implementation handoff. S-a0efd326 is now accepted into implemented;
the epic remains WIP. Next actor: maintainer for separately authorized Git work
or epic sequencing.

Actual context: `/home/gbo/Projects/worktree-tickets-E-f44b10c1`,
`feature/E-f44b10c1-terminal-workflows`, base `master`. S-a0efd326 is implemented
after independent review; E-f44b10c1 remains WIP. Both roles remain `agent`. Preflight
passed before implementation and again before handoff; an initially observed
transient board lock disappeared without removal or recovery. Existing dirty
implementation work was preserved. All Git test mutations were in disposable
repositories under `/tmp/opencode`; no workspace checkout/reset/stash/merge/
commit/push, master-checkout edits, sibling starts, or ancestor transitions.

### Independent review evidence

- Inspected the actual dirty runtime/test/documentation diff and parent intent.
  Preflight passed after a transient lock disappeared without removal, and again
  immediately before review edits. Existing dirty work belongs to the sidecar
  implementation and was preserved; no deliverable fixes were made in review.
- Reused the exact prior acceptance fixture with only the expected outcome
  changed: unterminated LF, double-LF, and CRLF legacy sections now decode to
  identical bytes before/after acceptance. Reused the exact prior CRLF merge
  fixture: successful dry run now leads to successful real integration, and the
  saved integration-tree ticket bytes equal the approved source bytes.
  The relevant fixes are migration-before-evidence in `persist`/`transition`
  and byte-decoded comparisons in both integration validation/duplicate guards.
- Separate public-CLI matrix: **18 combinations**, LF/CRLF/mixed section endings
  crossed with absent final newline, LF, double LF, trailing space/tab, CRLF,
  and lone CR. Every combination passed acceptance, migration, ticket commit,
  final integration/archive, duplicate-integration refusal, final-base-only
  clone reads, dry-run reopen, and real reopen. Two legacy sections per ticket
  retained exact decoded bytes and ordering, duplicate/unknown/malformed rows,
  old acceptance evidence, and following current Handoff prose. Visible evidence
  and prose each occurred exactly once. Only accepted/committed/archived/reopened
  events were added; no creation or missing historical events were invented.
  Script: `/tmp/opencode/S-a0efd326-fresh-newline-probe.py`;
  log: `/tmp/opencode/S-a0efd326-fresh-newline-review.log`;
  fixtures: `/tmp/opencode/independent-history-review-urh8_fhb` and
  `/tmp/opencode/independent-history-review-enh_7n_n`.
- Independently inspected and reran `/tmp/opencode/review_s_a0efd326.py`:
  all four kinds and owned placements, bounded repeated-cycle default reads,
  unchanged descendants, quoted paths, exact failed-commit/index rollback,
  retained epic-to-group integration, final group cleanup, final-base-only
  history/show/reopen with automatic ancestors, unchanged sibling, and
  target-only sidecar divergence refusal/nonmutation passed.
  Log: `/tmp/opencode/S-a0efd326-fresh-cli-review.log`;
  fixtures: `/tmp/opencode/independent-history-review-nv03dizy`.
  Also directly inspected all four saved archive records in that fixture:
  one acceptance/commit/archive observation each, no inline logs, exact task
  CRLF envelope, and unduplicated visible evidence/Handoff.
- Additional disposable public-CLI probe preserved unknown-version rows,
  malformed raw rows/legacy-shaped JSON, CRLF whitespace, and an unterminated
  last sidecar row as exact prefixes through commit/integration/archive/reopen:
  `/tmp/opencode/independent-history-review-2rbwkwua/unknown sidecar rows`.
- Fresh focused runs, all with `TMPDIR=/tmp/opencode`, timeout **360000ms**:
  `python3 -m unittest discover -s tests -p test_history.py -v`:
  **27 passed, 30.892s**; `test_release.py`: **20 passed, 52.380s**;
  `test_retained.py`: **31 passed, 36.247s**; `test_archive.py`:
  **53 passed, 34.818s**. These exercise exact ancillary ownership, symlink
  refusals, archive divergence, transaction rollback/recovery, and no invented
  events. Logs: `/tmp/opencode/S-a0efd326-fresh-{history,release,retained,archive}-review.log`.
- Fresh full run:
  `env TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`,
  timeout **360000ms**: **322 passed, 243.429s**.
  Log: `/tmp/opencode/S-a0efd326-fresh-full-review.log`.
  `./work --root . check`: **OK, 28 tickets**; `git diff --check`: **passed**.

The ordinary documented multi-file interruption limitation remains unchanged;
no new blocker or unverified acceptance criterion was found. After story
acceptance, the next actor is the maintainer for separately authorized Git work
or epic sequencing. Do not accept the epic, start siblings, or commit/push this
workspace as part of this review.

### Retained implementation context

### Fixes

- **R1: preserve legacy sections before adding acceptance evidence.**
  `.work/tools/work.py` now passes pending acceptance evidence from `transition`
  to `persist`. Persistence first migrates the untouched original sections into
  envelopes, then appends visible acceptance evidence to the remaining prose.
  `append_acceptance_record` no longer inserts/splits/rejoins legacy text or
  strips existing prose endings. This covers LF, CRLF, mixed endings, final-
  newline absence, trailing whitespace, and multiple History sections. The
  FORMAT lossless guarantee is unchanged and explicitly documents this ordering.
- **R2: compare approved integration content without newline translation.**
  Both the merged-ticket validation and the already-integrated-container guard
  now decode actual UTF-8 bytes rather than using universal-newline `read_text`.
  CRLF prose is not normalized away to make integration pass. The shared path
  serves both final-base and retained epic-to-group integration. Checked the
  affected read/write boundaries: live reads, sidecars, archived Git blobs,
  persistence rollback, retained maps, board restoration, and saved descendants
  already preserve bytes/newlines; the two remaining ticket-comparison reads
  were corrected. Other `read_text` uses concern templates/configuration/journals.

### Permanent public CLI regressions

- `tests/test_history.py`:
  `test_accepting_adopted_review_preserves_exact_legacy_endings` constructs old
  review records without a new-writer migration, then compares `work history`
  before/after `done`. Its 18 LF/CRLF/mixed × ending cases verify exact decoded
  bytes, dry-run nonmutation, visible evidence, and no duplicate migration on
  reopen. Before the fix, 16 cases failed with added/changed newline endings.
- Three `test_*_legacy_acceptance_integration_archive_and_reopen` tests exercise
  LF/CRLF/mixed task and epic bodies, unknown/malformed/duplicate rows, multiple
  sections (including an unterminated trailing section), following Handoff prose,
  acceptance, commit, integration, duplicate-integration refusal, archive reads,
  and reopen from a fresh final-base-only clone. Envelope bytes and event prefixes
  remain exact, evidence/prose visible, and migration occurs only once.
- `tests/test_release.py`:
  `test_retained_integration_preserves_crlf_prose_and_legacy_history` checks exact
  approved Markdown/history bytes on the group branch, no archive event, and
  lossless reopen. Before the fix its actual merge failed with
  `Merge changed an approved ticket` after a successful dry run.
- `docs/FORMAT.md` clarifies migrate-before-evidence ordering without weakening
  the envelope contract. No unrelated runtime refactor or format change added.

### Verification evidence

- `env TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -p test_history.py -v`:
  **27 passed, 29.447s** (final focused run).
- Same discovery with `-p test_release.py`: **20 passed, 50.548s**.
- `env TMPDIR=/tmp/opencode python3 -m unittest discover -s tests -v`:
  **322 passed, 240.389s**, configured timeout **360000ms** (final full run).
  Includes archive/commit rollback/recovery and ancillary/symlink validation.
- `./work --root . check`: **OK, 28 tickets**; `git diff --check`: **passed**.
- Reran the existing reviewer-authored public CLI probe
  `env TMPDIR=/tmp/opencode python3 /tmp/opencode/review_s_a0efd326.py`:
  **passed** all-four-kind placement, bounded repeated-cycle reads, CRLF legacy
  migration, exact failed-commit rollback, retained integration, final group
  cleanup, base-only history/show/reopen with automatic ancestors and unchanged
  sibling, quoted paths, and target-only sidecar divergence refusal/nonmutation.
  Saved fixtures: `/tmp/opencode/independent-history-review-02q296ap`.

The implementation evidence above is retained for diagnosis. The fresh independent
review section supersedes its former pending-review directions; all five criteria
are now confirmed by independent checks. Epic acceptance and workspace Git
mutations remain outside this story review.


## Acceptance record

2026-11-14T22:32:35+00:00 — agent: Fresh independent review: inspected runtime/tests/docs diff; exact prior acceptance and CRLF integration repros pass; 18 LF/CRLF/mixed-ending combinations preserve exact legacy envelopes and visible evidence through commit, integration, archive and base-only reopen; all-four-kind and target-only divergence probes pass; focused history/release/retained/archive suites pass (27/20/31/53); full unittest discovery 322 passed in 243.429s with 360000ms timeout; board check OK (28), git diff --check clean. Details and logs in Handoff.
