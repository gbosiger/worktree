# Ticket format

`.work/{backlog,wip,review,implemented,done}/` contains top-level epics or optional groups.
Each group/epic has its own `{backlog,wip,review,implemented,done}/` child folders. Group
status folders contain epic directories; epic status folders contain story and
task Markdown files. Every group/epic has a `README.md` describing its scope.

One optional group level; no recursive groups. Group = larger outcome; epic =
feature; story = behavioral increment; task = supporting work.

Every ticket's immediate status folder must match its metadata. For example:

```text
.work/wip/E-a1b2c3d4-search/README.md
.work/wip/E-a1b2c3d4-search/review/S-1234abcd-title.md
.work/wip/E-a1b2c3d4-search/done/T-87654321-tests.md
.work/wip/G-11223344-discovery/backlog/E-55667788-filters/README.md
```

Names are `E-<8 hex digits>-slug/README.md`, `G-<8 hex digits>-slug/README.md`,
`S-<8 hex digits>-slug.md`, and `T-<8 hex digits>-slug.md`. IDs are immutable,
random, checked for local uniqueness, and never deliberately reused. `check`
detects duplicate IDs after merges. Use ID references in prose; repair path links
after moves. Empty status folders are optional; new containers include `.gitkeep`
files, and the CLI creates missing folders when needed.

## Metadata

Metadata is a JSON object between `---` lines. JSON is a YAML-compatible subset;
use double-quoted strings, arrays, and null, not unrestricted YAML. Human prose
follows the closing line. Preserve unknown keys and the prose body when editing.

Required fields: `id`, `kind`, `title`, `status`, `parent`, `depends_on`.
Optional fields: `implementer`, `reviewer`, `branch`, `base_branch`.
`parent` is an ID or null. `depends_on` is an array of ticket IDs, not paths.

```markdown
---
{
  "id": "T-1234abcd",
  "kind": "task",
  "title": "Verify search behavior",
  "status": "backlog",
  "parent": "E-a1b2c3d4",
  "depends_on": []
}
---
# Verify search behavior

## Acceptance criteria

- [ ] Search returns matching titles.
```

## Ticket state history

### Current sidecar contract (v2)

**Incompatible draft-format change, S-a0efd326:** tracked sidecars supersede the
inline v1 contract below (T-f7d4aef3/S-56c90e4f). Do not alternate old/new toolkit
writers. Normal ticket Markdown contains current state, criteria, acceptance
evidence, and Handoff, not transition logs. Default `work show ID` excludes legacy
inline history too, even for archived files. `work history ID` explicitly prints
only history, for live or archived tickets; absent history gives empty output.
Both reads leave files unchanged.

Layout (standalone epics omit the group):

```text
.work/wip/G-11223344-release/.history/.G-11223344.history
.work/wip/G-11223344-release/wip/E-a1b2c3d4-search/README.md
.work/wip/G-11223344-release/wip/E-a1b2c3d4-search/.history/.E-a1b2c3d4.history
.work/wip/G-11223344-release/wip/E-a1b2c3d4-search/.history/.S-1234abcd.history
.work/wip/G-11223344-release/wip/E-a1b2c3d4-search/.history/.T-87654321.history
```

Each container's own sidecar is inside its directory, beside its README; stories
and tasks use their epic's `.history/`, independent of the leaf's status folder.
Container moves carry sidecars; unchanged descendants receive no new events.
Names use immutable IDs, not titles. Track these files with `.work`; do not ignore
`.history/`.

UTF-8, one TSV record per line, **exactly six fields**, including empty fields:

```text
<timestamp><TAB>v2<TAB><event><TAB><from><TAB><to><TAB><note><LF>
```

Delimiters are literal tabs, never timestamp dots. Observed events use UTC ISO
8601 milliseconds (`2026-11-14T18:30:45.123Z`). Event names and endpoints retain
the meanings in the legacy table below, but without the `from`/`to` keywords.
Creation has an empty from; archive has an empty to; optional note is empty by
default (tabs/CR/LF in new notes become spaces). Example, with `\t` denoting tabs:

```text
2026-11-10T09:12:03.000Z\tv2\tcreated\t\tbacklog\t
2026-11-10T09:15:42.123Z\tv2\tstarted\tbacklog\twip\t
2026-11-12T16:04:18.456Z\tv2\treviewed\twip\treview\t
2026-11-13T16:05:00.345Z\tv2\tcommitted\timplemented\tdone\t
2026-11-14T08:00:11.678Z\tv2\tarchived\tdone\t\t
2026-11-14T09:30:22.901Z\tv2\treopened\tdone\tbacklog\t
```

All four kinds record creation and actual transitions. Automatic completed
ancestor reopen records prior state → WIP; selected reopen records prior state →
backlog. Only observed events get timestamps; missing creation/history is unknown.
**Row order is authoritative**, including tied timestamps and backward clocks.
Never sort or deduplicate. Incompatible future syntax requires another version.
Malformed/unknown rows and versions remain verbatim; explicit history surfaces
them without guessing reconstructed state.

Final integration saves `archived` in the integration tree **before** cleanup so
a fresh base-only clone retains it. Until cleanup succeeds it denotes planned
removal, not proof that removal occurred. Recovery reuses journaled bytes/dates,
not new events. Epic-to-group integration retains done records and adds no archive
event. Ordinary Git deletions remain archives but invent no archive timestamp.

#### Lossless legacy compatibility

Reads never migrate files. An actual edit/transition, ticket commit, final
integration, or archive restoration migrates each old `## History` section to one
six-field envelope, removing only that section from Markdown:

```text
\tv2\tlegacy\t\t\t"## History\n\n<exact original text, JSON-escaped>\n"
```

Timestamp/from/to are empty: an envelope is preserved source text, **not an
inferred event**. JSON decoding the last field recovers the entire section:
heading, whitespace, blank and duplicate rows, unknown/malformed entries, and
final newline (or its absence). Acceptance migrates the original sections before
adding evidence or separators, so it cannot change their endings.
Legacy v1 syntax and timestamps remain unchanged
inside it. The section ends before the next level-two heading; following prose,
acceptance evidence, and Handoff stay visible. Fenced examples are not sections.
Multiple sections become separate envelopes in original order. When both formats
exist, envelopes precede existing sidecar bytes; relative chronology is unknown.
No deduplication or normalized parsing is lossless. Later writes cannot duplicate
migrated sections because they have left Markdown. No-op edits migrate nothing.
Explicit history presents this same envelope view of unmigrated live/archived
files without writing it. Old Git blobs are never retroactively rewritten.

Accepted Markdown remains archive authority; supplementary logs never establish
acceptance. Archive lookup reads the exact owned sidecar from the deletion
commit's parent snapshot even if manual deletion leaves the sidecar live.
Unsafe/undecodable supplementary blobs do not revoke acceptance, but explicit
history/restoration requires reconciliation instead of silently losing them.
Only exact owned paths are ancillary files: arbitrary files, misplaced
ID-shaped sidecars, and symlinks (including `.history` directory symlinks) are
refused. Commit journals include original/expected sidecar bytes and modes with
Markdown and index; rollback/recovery restores or publishes that exact map.
Dry runs, refusals, and no-ops append nothing.

Merging requires target history to be an exact byte prefix of source history
(including legacy envelopes); divergence or missing source history is refused
before writing. Incomparable archives must agree in Markdown **and** sidecar
history or require descendant reconciliation. After final cleanup, a follow-up
from the unchanged feature branch must explicitly reconcile/import the base's
archived sidecars (including archive rows) before reopening/reapproving. Never
drop target history to force integration.

### Previous inline v1 reference (superseded; compatibility input only)

The remainder of this section describes the old syntax, not the current writer.

A ticket file may contain an optional `## History` Markdown section that records
state transitions associated with the ticket's immutable ID. The section is
editable without the CLI: one event per line, ordered top to bottom, with plain
text after a fixed prefix.

> This was the inline format for S-56c90e4f. Current writers use v2 sidecars above.

### Event syntax

Each history event occupies one line:

```text
<timestamp> <version> <event> [from <status>] [to <status>] [<note>]
```

- `<timestamp>` — UTC date and time in ISO 8601 format with millisecond
  precision and a `Z` suffix, for example `2026-11-14T18:30:45.123Z`. UTC is
  required because it avoids daylight-saving ambiguity and keeps lexicographic
  order aligned with chronological order across machines and time zones.
- `<version>` — History format version. Current value: `v1`. A future
  incompatible change bumps this value; readers must preserve lines whose
  version they do not recognize.
- `<event>` — One of the event names listed below.
- `<status>` — A lifecycle status: `backlog`, `wip`, `review`, `implemented`,
  or `done`. Required for transitions and for `created`, which records the
  initial `to <status>` and has no `from`.
- `<note>` — Optional free-text note. Use it for details such as reviewer
  identity or move reasons, but do not encode required machine state in notes.

### Event names and transitions

| Event | Meaning | Typical form |
|---|---|---|
| `created` | Ticket written for the first time | `<ts> v1 created to backlog` |
| `started` | `backlog -> wip` | `<ts> v1 started from backlog to wip` |
| `reviewed` | `wip -> review` | `<ts> v1 reviewed from wip to review` |
| `returned` | Review returned to WIP | `<ts> v1 returned from review to wip` |
| `accepted` | `review -> implemented`, or `wip -> implemented` with explicit `--from-wip` opt-in | `<ts> v1 accepted from review to implemented` |
| `committed` | `implemented -> done` | `<ts> v1 committed from implemented to done` |
| `archived` | Accepted record removed after final integration | `<ts> v1 archived from done` |
| `reopened` | Returns a non-backlog ticket to backlog, restores an archived ticket to backlog, or reopens a completed/accepted ancestor to wip | `<ts> v1 reopened from done to backlog` |
| `moved` | Container relocated; descendants unchanged | `<ts> v1 moved container relocated` |

The `accepted` event may record `from wip to implemented` only when a reviewer
explicitly opts in with `work done ID --from-wip`, confirms the exact ticket ID
after a warning, and the ticket remains eligible. Ordinary acceptance requires
the `review` status; groups and epics are not eligible for the opt-in.

`moved` records a change of parent or path that does not alter the container's
own status. When a container's status changes because it is carried into a new
folder, record the corresponding transition event for the container only;
descendants do not receive events.

`reopened` records any transition that restores live status to a ticket. Use
`backlog` as the destination for an ordinary reopen or for archive restoration;
use `wip` when reopening completed or accepted ancestors as part of reopening
completed work. Container moves alone do not produce descendant events.

### Example: a story from creation through archive and reopen

```text
2026-11-10T09:12:03.000Z v1 created to backlog
2026-11-10T09:15:42.123Z v1 started from backlog to wip
2026-11-12T16:04:18.456Z v1 reviewed from wip to review by agent
2026-11-13T10:22:07.789Z v1 returned from review to wip
2026-11-13T14:55:33.012Z v1 reviewed from wip to review by agent
2026-11-13T16:01:00.345Z v1 accepted from review to implemented by agent
2026-11-13T16:05:00.345Z v1 committed from implemented to done
2026-11-14T08:00:11.678Z v1 archived from done
2026-11-14T09:30:22.901Z v1 reopened from done to backlog
```

### Example: reopening a completed ancestor to WIP

When completed work is reopened, accepted ancestors move to `wip` so their
historical acceptance records are preserved but their current status reflects
the reopened work:

```text
2026-11-14T10:00:00.000Z v1 reopened from done to wip
2026-11-14T10:00:00.000Z v1 reopened from implemented to wip
```

### Ordering and clock behavior

The canonical order of events is the order of lines in the section, top to
bottom. Timestamps should be monotonically non-decreasing; when two events
share a timestamp or a clock correction makes a later line earlier than a
previous line, line order still determines sequence. Readers may warn about
non-monotonic timestamps but must not reorder lines.

### Missing history and observed transitions

A ticket with no `## History` section has no recorded history. Its current state
is the value in the metadata `status` field; no creation time or prior
transitions can be inferred.

When history is present, a transition is fully observed when the `from`
status of an event matches the `to` status of the previous event. A mismatch
means one or more events are missing. A creation event has no `from` and must
be the first line.

`archived` records removal of an accepted ticket while retaining its prior
status. For continuity checking, an `archived from <status>` line preserves
`<status>` as the retained record; the next event's `from` may match that
retained status even though the archive line itself has no `to`. The retained
status means the ticket was last accepted at that status before removal, not
that it is currently in that status.

### Existing tickets adopted by a new toolkit

A ticket created before history recording began has no `created` event. The
first observed event in its history is whatever transition the new toolkit
records first, for example `started from backlog to wip`. Do not synthesize a
`created` event or timestamp for an existing ticket.

Readers must treat missing events as unknown history, not as proof that no
transitions occurred. A history whose first event's `from` matches the ticket's
initial known status, or whose endpoints match the current metadata status,
does not establish a complete history. Older toolkits, manual edits, or
restoration from partial archives may have omitted events. Display and `check`
warnings should reflect missing or uncertain history without inventing data.

### Partial writes, malformed logs, and manual edits

Writers append whole, syntactically complete lines. A partial write may leave
the last line truncated; readers must ignore or reject malformed final lines
rather than crash.

Malformed lines, unknown event names, and unrecognized versions must be
preserved verbatim. Readers may skip them for state reconstruction but should
surface them in `check` warnings.

Manual edits are allowed. Editors should keep the latest event's `to` status
consistent with the metadata `status` field and preserve any unknown keys in
the JSON metadata and any prose sections.

### Which kinds record history

All ticket kinds that participate in the lifecycle record history in their
Markdown file:

- Groups (`G-*`) and epics (`E-*`) in their `README.md`
- Stories (`S-*`) and tasks (`T-*`) in their `.md` file

A newly created ticket has `## History` starting with a single `created` event
whose `to` status matches the ticket's initial metadata status, normally
`backlog`.

### Relationship to acceptance evidence and archive records

History events supplement, not replace, existing `## Acceptance criteria`
records, acceptance evidence, and handoff notes. Existing acceptance evidence
remains valid and is never rewritten to add timestamps. Events are recorded
when transitions occur, not reconstructed afterwards.

No playback UI is specified here; the format is a human-readable log and a
stable input for future timeline tools.

## Committed records and file-history archive

`implemented` means accepted and waiting for a ticket-linked commit; `done`
means committed and retained with the feature. `work commit` moves selected
implemented records to done in the implementation commit, using their IDs/titles
for its message. Ordinary ticket commits never delete these records.

`work merge ID` integrates a fully committed group or epic into its recorded base.
An epic targeting its WIP parent group's branch uses a regular two-parent merge
and retains its done tree. Final integration (standalone epic or group) uses a
squash commit containing the complete done tree, followed by a separate automatic
cleanup commit. Previously archived descendants are restored recursively first.
Thus both final-base commits survive even if feature/release branches are
discarded, and no intermediate feature commit is required for recovery. This
extends the draft epic-only merge interface without changing ticket metadata or
status folders; existing standalone-epic recovery journals remain supported.

An archived ticket is a previously committed, accepted done file that a later
commit removes. Its immutable filename ID locates it in Git's file changes;
the deleted file's blob contains the complete ticket. No commit-message marker,
ticket list, or special subject is required. Ordinary Git deletion commits work
as well as the post-merge cleanup.

The reader validates the saved ticket's done status, reviewer, checked criteria,
timestamped acceptance evidence, and original done path. A rename/status move
that leaves the ID present in the resulting tree is not an archive. Unfinished,
invalid, or non-regular deleted files do not become accepted records.
If a later/conflicting unfinished deletion would expose an older approval as
current completion, lookup fails until the saved ticket is restored/reconciled;
it does not silently reuse that stale approval.

The cleanup creates a short message naming the container:

```text
chore: archive completed container [E-a1b2c3d4]
```

The full `## Completed tickets` list remains on the integration commit; it is a human summary, not a lookup index. The cleanup's first-parent tree
stores accepted files as ordinary UTF-8 Markdown under their done paths; the
cleanup commit removes those paths. Ordinary implementation commits never delete
the queue; new tickets are first retained as done files in their commit.

Parent links remain the `parent` IDs inside the saved metadata. Reopening follows
those links to live or deleted epics/groups; containers need not have been removed
in the same commit as their children. Missing parent records block restoration
rather than inventing a container. Lookup records include a computed SHA-256
and the deletion commit's provenance.

Keep the integration and cleanup commits separate on the base branch. Squashing
those two together would remove the only saved ticket tree. Copying a message
cannot preserve deleted content. Files never committed before deletion cannot
be recovered by this reader.

History reads all commits reachable from HEAD. A descendant record supersedes
older occurrences; identical incomparable contents coalesce with their commit
provenance, while divergent contents require explicit descendant reconciliation.
Live reopened content takes precedence for current status. Missing IDs, missing
objects, and shallow history never imply acceptance; no automatic fetch occurs.
