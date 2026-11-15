# Python module layout

## Decision: keep the runtime together

Keep [`.work/tools/work.py`](../.work/tools/work.py) intact for the terminal
workflow changes (T-10e609cd). This assessment uses **b777eed**, after history
moved to tracked per-ticket sidecars, not the superseded inline-history design.
The module is 3,627 lines / 182,658 UTF-8 bytes, but that is not the amount a
contributor needs to load for each change.

Completion already has a contiguous provider section. Moving it would give that
section a filename, but would not remove its need to understand live-board reads,
root discovery, and the CLI's option vocabulary. Sidecar helpers are also mostly
contiguous; moving them would separate the representation from the mutation and
recovery policies that must still be read together. The comparison below does
not demonstrate enough reading savings to justify new interfaces and packaging
risk in this epic. This is not a permanent ban on modules: revisit when a
responsibility can hide policy behind a stable interface, or a second consumer
can actually avoid reading the orchestration.

## Code map

Names are the maintained search anchors; line numbers are a snapshot at b777eed.
All runtime symbols below are in `work.py`.

| Question | Start here, then follow | Snapshot lines |
| --- | --- | --- |
| What IDs/options does Bash suggest? | `complete` → `completion_candidates` → token helpers; `COMMANDS`, `COMMAND_OPTIONS`, `ID_COMMANDS`, `VALUE_OPTIONS`; `_completion_records` → `records` → `read`; `_nearest_board_root` / `root_at` | 32–74, 722–769, 3123–3403 |
| How does the shell reach the provider? | `COMPLETION_SCRIPT` invokes hidden `complete`; `main` dispatches it **before** the board lock, validation, or archive lookup | 3375–3403, 3496–3512 |
| Where are actual live state changes persisted? | `transition` → `persist` → `_read_sidecar`, `_migrate_inline_to_sidecar`, `history_event`, `_write_text`, `write`, rename; inspect the exception rollback, not just the event formatter | 81–263, 736–746, 1065–1118, 1608–1702 |
| What bypasses ordinary transition orchestration? | `create` writes a created sidecar; `setup_branch_start` ultimately calls `persist`; `commit_prepare` validates owned sidecars/removal units; `retained_plan` builds committed sidecars and file maps, applied/recovered by `retained_apply` / `retained_recover` | 1138–1181, 1482–1605, 1837–1918, 2255–2448 |
| How are archived logs found and restored? | `Archives` → `archive_history` → `TicketFileHistory` / `ArchiveObjects`; `lookup` → `reopen_tickets` → `restore` (or `persist` for live ancestors); `history_command` explicitly reads logs | 266–711, 1184–1264, 1705–1782, 3406–3419 |
| How does integration preserve accepted content and sidecars? | `merge_command` → `merge_board_plan` (including nested `subtree_history` / `target_history_diverged`), `merge_saved_descendants`, `merge_restore_board`, `merge_group_revisions`; `merge_signature` / `_strip_history` compare acceptance prose separately from logs; `merge_matches` checks integration/cleanup publication | 1051–1062, 2518–2774, 2777–3040 |
| How does final cleanup preserve files and recover interrupted deletion? | `merge_command` → `commit_prepare` → `commit_apply`; `commit_snapshot_needed` / `commit_snapshot_message` describe the optional pre-deletion snapshot; `commit_journal` saves bytes/modes/indexes; `commit_recover` → `commit_publication` distinguishes published cleanup from rollback (version 3 dispatches to `retained_recover`) | 1837–1918, 1941–1955, 1987–2191, 2364–2403, 2920–2921, 2997–3023 |

Important boundaries:

- Completion loads **live Markdown only**; it does not follow `Archives` or scan
  Git history. Suggestions are not the transition/acceptance gate.
- Sidecar placement belongs to the owning container, not the leaf's status
  directory. `persist` migrates legacy blocks losslessly before adding acceptance
  prose, appends only for changed status, and attempts rollback on failed writes.
- Retained commits do **not** use `persist`: `retained_plan` carries unselected
  logs unchanged and appends selected tickets' committed events. Follow file-map
  application and recovery when assessing partial failures.
- Archive lookup captures the sidecar from the deletion's first-parent snapshot.
  Reopening restores saved prose, unknown metadata, acceptance evidence, and
  sidecar text, adding a reopen event. Integration checks history divergence
  separately from acceptance signatures. These are not just TSV-codec concerns.
- Final-base cleanup is not just a Git subprocess: `commit_prepare` validates
  sidecar ownership/staged bytes and includes sidecars in removal units.
  `commit_apply` journals every unit's files and modes before deleting them,
  optionally committing a preservation snapshot first. `commit_recover` restores
  those bytes/modes unless `commit_publication` proves the exact expected cleanup
  published. A snapshot alone does not prove cleanup; rollback retains that
  snapshot. Both retained commits and final cleanup use this publication policy
  and the durable `commit_journal` writer.

See [format](FORMAT.md#ticket-state-history),
[lifecycle](LIFECYCLE.md#archived-tickets), and
[installation](INSTALLATION.md#make-the-command-available) for the contracts.

## Comparison method and plausible split

The counterfactual is two cohesive leaf modules beside `work.py`:

- `completion.py`: completion tables, shell script, parsing helpers and provider.
  Receive `records`, `root_at`, `STATES`, and `KINDS` explicitly rather than
  importing the command module back. Keep `complete` / `completion_command` as
  CLI adapters in `work.py`; pass the launcher path to script generation.
- `history.py`: sidecar naming, TSV encoding/rendering, legacy migration, safe
  sidecar reads, and history stripping. Keep `sidecar_history_lines` as a
  board-reading adapter in `work.py`. Raise `ValueError` directly rather than
  importing `fail`. Keep all ticket writes, archive traversal, merge decisions,
  and rollback in `work.py`; extracting those too would be a much broader change.

The script below specifies exactly which whole definitions/constants to read for
four bounded questions. Count inclusive physical source lines, including internal
comments/docstrings/blanks, and their UTF-8 bytes. Count each selected definition
once per question, not its enclosing span or each call. This is a reproducible
reading estimate, **not** tokens, latency, or a complete transitive call graph.
The preservation row deliberately includes retained commits, integration, and
final-cleanup snapshot/deletion/recovery, including removal-unit validation,
durable journaling and publication checks: an event helper alone cannot establish
preservation.

Common entry context is measured separately: imports/constants/`fail`, `main`,
`locked`, `check`, and `ancestors`. Add it once when tracing the command from the
CLI; some constants/`ancestors` overlap the rows, so do not sum blindly. Branch
setup policy, commit eligibility/selection (`completed_queue` / `commit_select`),
acceptance/message formatting (`commit_message`), Git subprocess/context wrappers
(`_git`, `_git_ok`, `commit_branch`, `commit_index`), merge target/cleanliness
setup, test files, and format/lifecycle docs are outside the focused budgets unless
named. `commit_prepare` is included despite its eligibility checks because it
also defines which sidecars are preserved/deleted. Follow the code map for those
questions. Standard-library imports are not file crossings in this comparison.

The split is a relocation estimate using the **same** definitions, not a claim
that unimplemented glue is free. Its budgets exclude new imports, explicit
dependency parameters, adapter changes, and packaging/test changes; therefore
they are optimistic lower bounds. Module ownership is printed by the script.

<!-- layout-measurement -->
```sh
python3 - <<'PY'
import ast
from pathlib import Path

p = Path('.work/tools/work.py')
lines = p.read_bytes().splitlines(keepends=True)
tree = ast.parse(b''.join(lines).decode('utf-8'))
nodes = {}
for n in tree.body:
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
        nodes[n.name] = n
    elif isinstance(n, ast.Assign):
        for target in n.targets:
            if isinstance(target, ast.Name):
                nodes[target.id] = n

def names(text):
    return set(text.split())

completion = names('''
COMMANDS COMMAND_OPTIONS ID_COMMANDS ID_KINDS VALUE_OPTIONS COMPLETION_SCRIPT
_nearest_board_root _completion_records _is_option_token _dequote_shell_word
_command_and_prefix _value_option_context _positional_index _already_selected
_create_kind completion_candidates
''')
history = names('''
HISTORY_HEADING HISTORY_VERSION HISTORY_DIR SIDECAR_SUFFIX _SIDECAR_NAME_RE
_history_timestamp history_event _transition_event _sidecar_path _sidecar_path_id
_sidecar_lines _render_sidecar_records _append_sidecar_record _split_inline_history
_migrate_inline_to_sidecar _safe_sidecar _read_sidecar _history_lines _strip_history
''')
codec = names('''
HISTORY_HEADING HISTORY_VERSION HISTORY_DIR SIDECAR_SUFFIX _SIDECAR_NAME_RE
_history_timestamp history_event _transition_event _sidecar_path
_append_sidecar_record _split_inline_history _migrate_inline_to_sidecar
_safe_sidecar _read_sidecar
''')
io = names('read records get write _write_text fail')
profiles = {
    'Completion lookup': completion | names('''
        complete completion_command STATES KINDS root_at read records fail
    '''),
    'Live state writes': codec | io | names('''
        transition _confirm_from_wip persist lookup children append_acceptance_record
    '''),
    'Archive read and reopen': codec | io | names('''
        _sidecar_path_id _archive_json _archive_ticket _archive_record _archive_git
        ArchiveObjects _ticket_path_id TicketFileHistory archive_history Archives
        lookup ancestors children ensure_container_states reopen_tickets restore
        persist append_acceptance_record history_command
    '''),
    'Commit/merge preservation': codec | io | names('''
        _sidecar_path_id _strip_history retained_plan file_map_apply
        retained_apply retained_recover encode_files decode_files commit_command
        commit_prepare commit_apply commit_recover commit_publication
        commit_snapshot_needed commit_snapshot_message commit_journal merge_matches
        merge_board merge_subtree merge_signature merge_revision_signature
        merge_board_plan merge_restore_board merge_saved_descendants
        merge_group_revisions merge_command
    '''),
}

def selected_lines(symbols):
    result = set()
    for name in symbols:
        n = nodes[name]
        start = min([n.lineno] + [d.lineno for d in getattr(n, 'decorator_list', [])])
        result.update(range(start - 1, n.end_lineno))
    return result

def counts(indices):
    return len(indices), sum(len(lines[i]) for i in indices)

def size(indices):
    count, byte_count = counts(indices)
    return f'{count} lines / {byte_count} bytes'

assert counts(set(range(len(lines)))) == (3627, 182658)
print('Whole runtime:', size(set(range(len(lines)))))
shared = set(range(nodes['fail'].end_lineno))
shared |= selected_lines(names('main locked check ancestors'))
assert counts(shared) == (374, 20830)
print('Shared entry context:', size(shared))
# For each profile: total, work.py ownership, and leaf ownership.
expected = {
    'Completion lookup': ((335, 12951), (45, 1991), (290, 10960)),
    'Live state writes': ((321, 15690), (221, 11054), (100, 4636)),
    'Archive read and reopen': ((789, 39420), (685, 34584), (104, 4836)),
    'Commit/merge preservation': ((1193, 68256), (1077, 62909), (116, 5347)),
}
cleanup = names('''
commit_apply commit_recover commit_publication
commit_snapshot_needed commit_snapshot_message
''')
assert cleanup <= profiles['Commit/merge preservation']
assert counts(selected_lines(cleanup)) == (195, 10935)
related = names('commit_prepare commit_journal merge_matches')
assert related <= profiles['Commit/merge preservation']
assert counts(selected_lines(related)) == (103, 6156)
for label, symbols in profiles.items():
    assert counts(selected_lines(symbols)) == expected[label][0], label
    print(label + ':', size(selected_lines(symbols)))
    for owner, subset in (
        ('work.py', symbols - completion - history),
        ('completion.py', symbols & completion),
        ('history.py', symbols & history),
    ):
        if subset:
            assert counts(selected_lines(subset)) == expected[label][
                1 if owner == 'work.py' else 2
            ], (label, owner)
            print('  proposed ' + owner + ':', size(selected_lines(subset)))
PY
```

<!-- layout-results -->
The shared entry context is **374 lines / 20,830 bytes**. Focused results and
navigation are recorded below. A file crossing is a switch between
runtime source files while following the displayed representative reading path;
repeated calls/returns are not counted. The checkout launcher adds one file and
one crossing to **both** layouts (`work` → `work.py`). It is excluded here.

| Reading question | Current lines / bytes | Proposed ownership: lines / bytes | Runtime files: keep → split | Representative crossings: keep → split |
| --- | --- | --- | --- | --- |
| Completion lookup | 335 / 12,951 | work: 45 / 1,991; completion: 290 / 10,960 | 1 → 2 | 0 → 2 (`work.py` adapter → completion provider → `work.py` board reader) |
| Live state writes | 321 / 15,690 | work: 221 / 11,054; history: 100 / 4,636 | 1 → 2 | 0 → 2 (`work.py` transition/persist → history helpers → `work.py` writer/rollback) |
| Archive read and reopen | 789 / 39,420 | work: 685 / 34,584; history: 104 / 4,836 | 1 → 2 | 0 → 2 (`work.py` archive/reopen → history helpers → `work.py` restore/write) |
| Commit/merge preservation | 1,193 / 68,256 | work: 1,077 / 62,909; history: 116 / 5,347 | 1 → 2 | 0 → 2 (`work.py` plan → history helpers → `work.py` apply/snapshot/delete/recover) |

The last row covers mutation/recovery through final cleanup, not archive discovery
or all Git helpers; use the archive row as well to trace the saved-record source.
Its corrected budget includes the previously omitted five snapshot/cleanup/
publication definitions (**195 lines / 10,935 bytes**) plus `commit_prepare`,
`commit_journal`, and `merge_matches` (**103 lines / 6,156 bytes**) for sidecar
removal-unit validation, durable recovery data, and exact integration/cleanup
publication checks. Rows overlap, so their sum is not a total maintenance budget.

In the current layout these are symbol jumps within one file, not zero navigation.
In the proposed layout there is one new local import per leaf module in `work.py`
and no reverse imports; the completion-to-board jump follows an injected callable.
Across all four questions, the split requires three runtime files instead of one.
Imports must preserve exception behavior and patch points in tests that currently
load the runtime directly with `importlib.util.spec_from_file_location`.
The corrected preservation path leaves 1,077 of its 1,193 lines in `work.py`:
extracting 116 codec lines does not hide the snapshot/deletion/recovery policy.
The larger, more complete budget therefore does not justify the proposed leaf
split; it still needs the same definitions plus the additional interface context.

### Packaging tradeoff

The [launcher](../work) uses `runpy.run_path`, not a package entry point.
`install` currently copies exactly `.work/tools/work.py` plus `work` and the
assets. A split would require copying the new modules, establishing a reliable
import search path under both `runpy` and direct file-based test imports, and
preserving `TOOLKIT` and completion-executable resolution from unrelated working
directories. It cannot be validated merely by importing from the checkout root.
None of those costs buys a smaller focused reading budget in this comparison.

## Handoff to terminal workflow verification (T-6bab2842)

No runtime, launcher, installer, or import locations changed. Carry the **keep**
decision into the walkthrough; use this code map rather than loading the whole
runtime. Existing relevant regression locations (not new test results):

- [`tests/test_completion.py`](../tests/test_completion.py): provider, roots,
  read-only behavior, shell/installed invocation.
- [`tests/test_history.py`](../tests/test_history.py): sidecars, legacy migration,
  failed writes, archive history, and reopen.
- [`tests/test_retained.py`](../tests/test_retained.py),
  [`tests/test_archive.py`](../tests/test_archive.py), and
  [`tests/test_release.py`](../tests/test_release.py): retained records, archive
  resolution, integration, final-cleanup snapshots/deletion, and recovery.
- [`tests/test_work.py`](../tests/test_work.py): lifecycle and installation.

This assessment is documentation-only, not evidence that the full terminal
walkthrough or test suite has passed. The implementing ticket records the actual
documentation/board checks; T-6bab2842 still owns checkout and installed-project
verification. If a later change extracts modules, rerun the measurement, update
this map, and verify both launchers, installer contents, direct imports, completion
from an unrelated directory, and the full test suite before claiming parity.
