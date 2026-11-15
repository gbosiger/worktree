---
{
  "id": "S-8ce9abfb",
  "kind": "story",
  "title": "Let a reviewer confirm acceptance from WIP",
  "status": "done",
  "parent": "E-f44b10c1",
  "depends_on": [],
  "implementer": "agent",
  "reviewer": "agent",
  "branch": null,
  "base_branch": null
}
---
# Let a reviewer confirm acceptance from WIP

An assigned reviewer may have finished a review task while the ticket itself is still in WIP. They need to see exactly which handoff they are skipping before accepting it.

## Behavior

When the reviewer opts in, show the target and ask for confirmation. On confirmation, recheck eligibility, record evidence, and move the ticket to implemented. If the ticket changed while waiting for input, its earlier eligibility cannot authorize the move. The opt-in waives only the review-state requirement.

## Acceptance criteria

- [x] Ordinary acceptance refuses WIP. Opting in names the ticket and asks for confirmation.
- [x] Declining or cancelling leaves the ticket unchanged.
- [x] Missing evidence or a mismatched reviewer still blocks acceptance after confirmation.
- [x] A successful confirmation records the move from WIP directly to implemented.

Requirements: [Direct acceptance from WIP](../../../../docs/requirements/terminal.md#direct-acceptance-from-wip).

## Handoff

Decisions recorded before and during implementation:

- Eligible kinds: stories and tasks only. Groups and epics still require ordinary review status because accepting a container skips more than one handoff.
- Opt-in syntax: `work done ID --by REVIEWER --evidence TEXT --from-wip`. No short alias.
- Noninteractive behavior: if stdin is not a TTY, the command refuses without hanging and without accepting. There is no `--yes`; affirmative confirmation is the exact ticket ID. Empty input, any other answer, cancellation, and EOF leave the ticket unchanged.
- Warning text names the ticket ID and title and says the review handoff will be skipped.
- Ordinary `work done` still refuses WIP. With `--from-wip`, the CLI warns, prompts, rechecks eligibility after the prompt, records normal acceptance evidence, and appends history `accepted from wip to implemented`. Dry run previews the pending confirmation and writes nothing.
- Bash completion: ordinary `done` still suggests review IDs; `done --from-wip` suggests eligible WIP story/task IDs. The flag is not suggested for other commands.
- Agent rule retained: review authorization remains explicit; the opt-in is mentioned in lifecycle/agent guidance as a human reviewer shortcut, not an agent auto-accept mechanism.

Paths changed:

- `.work/tools/work.py`: added `--from-wip` handling, confirmation prompt, re-read/recheck after confirmation, history event mapping, Bash completion logic, and argument parser option.
- `docs/FORMAT.md`: documented that `accepted from wip to implemented` is allowed only for the `--from-wip` opt-in.
- `docs/LIFECYCLE.md`: acceptance gate section describes the opt-in; agent guidance explicitly notes it is not an auto-accept mechanism.
- `docs/INSTALLATION.md`: updated Bash completion coverage to describe ordinary `done` and `done --from-wip` suggestions.
- `tests/test_from_wip.py`: new tests covering ordinary refusal, prompt text, decline/cancel/EOF/non-TTY, mismatched reviewer, missing evidence, ticket change during confirmation, successful WIP-to-implemented with evidence/history, dry run, and completion suggestion switch.

Commands/outcomes:

- `python3 -m unittest discover -s tests -v`: 258 tests passed.
- `./work --root . check`: OK: 27 tickets.

Gaps/notes:

- The implementation does not add a `--yes` flag and does not support noninteractive confirmation, per the explicit requirement.
- Container acceptance (groups/epics) still requires the ticket to be in `review` status.

Branch/worktree: feature/E-f44b10c1-terminal-workflows in /home/gbo/Projects/worktree-tickets-E-f44b10c1.
Epic E-f44b10c1 remains WIP.
### Independent review (agent, 2026-11-14)

Reviewed the actual implementation/documentation diff and new tests, rather than
relying on the implementation handoff or checked criteria. No blocking defects
found in the checks below.

- `python3 -m unittest discover -s tests -p test_from_wip.py -v`: 17 passed.
- `python3 -m unittest discover -s tests -v`: 258 passed in 182.261 seconds.
- Personally exercised the real `./work` launcher with PTYs on disposable boards
  inside this worktree: exact-ID confirmation accepted both a story and a task,
  recorded acceptance evidence and `accepted from wip to implemented`, and did
  not fabricate a review event.
- Ordinary WIP acceptance, non-TTY input containing the correct ID, missing
  evidence, mismatched reviewer, group/epic opt-in, and `--yes` were refused.
  Commands had bounded timeouts; non-TTY input did not hang.
- Decline, empty input, wrong ID, EOF, and SIGINT cancellation left all ticket
  Markdown byte-identical. Dry run also left Markdown/history unchanged.
- Changed reviewer, unchecked criteria, and added an unfinished dependency while
  the actual terminal prompt was pending. Correct-ID confirmation then refused
  acceptance and left the target WIP.
- Exercised generated completion in Bash: ordinary `done` suggested only review;
  `done --from-wip` suggested only WIP stories/tasks, not groups, epics, or backlog.
  Completion left ticket Markdown unchanged. Ordinary container acceptance still
  refused unfinished children.
- Read lifecycle and canonical agent guidance: review authorization remains
  explicit, and completion suggestions grant no permission.
- `./work --root . check`: OK, 27 tickets. `git diff --check`: passed.

Review outcome: PASS. All four checked acceptance criteria were independently
verified. Ordinary `./work done S-8ce9abfb --by agent --evidence "..."` succeeded
from review, without `--from-wip`; S-8ce9abfb is implemented and E-f44b10c1 remains
WIP on the branch/worktree recorded above. No implementation fixes are required.
Any ticket-linked commit is a separate, explicitly authorized Git action; this
review did not commit, push, merge, or accept the epic.

## Acceptance record

2026-11-14T18:34:03+00:00 — agent: Independent review: inspected code/docs diff; 17 new tests and full 258-test suite passed. Personally verified real PTY story/task confirmation, decline/empty/wrong-ID/EOF/SIGINT unchanged, non-TTY refusal without hanging, post-prompt reviewer/criteria/dependency revalidation, evidence/history, dry-run no writes, group/epic refusal, no --yes, generated Bash completion, accepted-children gate, and explicit agent review authorization. No blocking defects.

