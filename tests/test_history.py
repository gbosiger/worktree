import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
SCRIPT = SOURCE / '.work/tools/work.py'
spec = importlib.util.spec_from_file_location('work_history', SCRIPT)
work = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work)


class HistoryRecordingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.run_work('init')

    def run_work(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root), *args],
                                capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return (result.stdout.rstrip('\n') if args[0] == 'history' else result.stdout.strip()) if ok else result.stderr

    def create(self, kind, title='Example', parent=None):
        args = ['create', kind, title]
        if parent:
            args += ['--parent', parent]
        return self.run_work(*args)

    def history_lines(self, identity):
        return work.sidecar_history_lines(self.root, identity)

    def last_event(self, identity):
        lines = self.history_lines(identity)
        return lines[-1] if lines else None

    def assert_event_pattern(self, identity, pattern):
        lines = self.history_lines(identity)
        self.assertTrue(any(re.search(pattern, line) for line in lines),
                        f'{pattern!r} not found in history for {identity}: {lines}')

    def test_creation_records_created_event(self):
        for kind in ('group', 'epic', 'story', 'task'):
            with self.subTest(kind=kind):
                if kind in ('group', 'epic'):
                    identity = self.create(kind, f'{kind.title()} example')
                else:
                    epic = self.create('epic', f'Parent for {kind}')
                    identity = self.create(kind, f'{kind.title()} example', epic)
                path, meta, body = work.records(self.root)[identity]
                self.assertNotIn('## History', body)
                self.assertNotIn('v2 created to backlog', body)
                self.assertEqual(meta['status'], 'backlog')
                events = self.history_lines(identity)
                self.assertEqual(len(events), 1)
                self.assertRegex(events[0], r'v2 created to backlog$')

    def test_successful_transition_records_old_state_new_state_and_timestamp(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        path, meta, body = work.records(self.root)[story]
        work.write(path, meta, body.replace('- [ ]', '- [x]'))
        self.run_work('assign', story, '--implementer', 'agent', '--reviewer', 'human')
        self.run_work('start', story)
        event = self.last_event(story)
        self.assertRegex(event, r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z v2 started from backlog to wip$')
        self.run_work('review', story)
        self.assertRegex(self.last_event(story), r'v2 reviewed from wip to review$')
        self.run_work('done', story, '--by', 'human', '--evidence', 'Reviewed')
        self.assertRegex(self.last_event(story), r'v2 accepted from review to implemented$')

    def test_wip_review_wip_retains_both_events_in_order(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        path, meta, body = work.records(self.root)[story]
        work.write(path, meta, body.replace('- [ ]', '- [x]'))
        self.run_work('assign', story, '--implementer', 'agent', '--reviewer', 'human')
        self.run_work('start', story)
        self.run_work('review', story)
        self.run_work('start', story)
        lines = self.history_lines(story)
        self.assertEqual(len(lines), 4)
        self.assertRegex(lines[0], r'v2 created to backlog$')
        self.assertRegex(lines[1], r'v2 started from backlog to wip$')
        self.assertRegex(lines[2], r'v2 reviewed from wip to review$')
        self.assertRegex(lines[3], r'v2 returned from review to wip$')

    def test_moving_container_records_moved_for_container_not_descendant_story(self):
        group = self.create('group')
        epic = self.create('epic', parent=group)
        story = self.create('story', parent=epic)
        self.run_work('start', group)
        story_events = self.history_lines(story)
        self.assertEqual(len(story_events), 1)
        self.assertRegex(story_events[0], r'v2 created to backlog$')
        # Descendants carried by a container status change receive no event;
        # only the container whose status actually changed is recorded.
        self.assertEqual(len(self.history_lines(epic)), 1)
        self.assertRegex(self.last_event(epic), r'v2 created to backlog$')
        self.assertRegex(self.last_event(group), r'v2 started from backlog to wip$')

    def test_dry_run_and_refusal_leave_no_invented_transition(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        before = work.records(self.root)[story][0].read_bytes()
        self.run_work('start', story, '--dry-run')
        self.assertEqual(len(self.history_lines(story)), 1)  # creation only
        self.assertEqual(work.records(self.root)[story][0].read_bytes(), before)
        self.run_work('done', story, ok=False)
        self.assertEqual(len(self.history_lines(story)), 1)
        self.run_work('start', story)
        self.run_work('start', story, ok=False)  # Cannot start wip
        self.assertEqual(len(self.history_lines(story)), 2)

    def test_rollback_recovery_matches_persisted_result(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        path, meta, body = work.records(self.root)[story]
        work.write(path, meta, body.replace('- [ ]', '- [x]'))
        self.run_work('assign', story, '--implementer', 'agent', '--reviewer', 'human')
        self.run_work('start', story)
        before = self.history_lines(story)
        items = work.records(self.root)
        # Inject a filesystem failure during persist; the rollback must not add history.
        from unittest.mock import patch
        with patch.object(Path, 'rename', side_effect=OSError('injected')):
            with self.assertRaisesRegex(OSError, 'injected'):
                work.persist(self.root, items, story, dict(items[story][1], status='review'), items[story][2])
        self.assertEqual(self.history_lines(story), before)
        self.run_work('review', story)
        self.assertRegex(self.last_event(story), r'v2 reviewed from wip to review$')

    def test_older_ticket_without_log_still_transitions(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        path, meta, body = work.records(self.root)[story]
        # Remove the sidecar to simulate an older ticket with no recorded history.
        work._sidecar_path(path, meta['kind'], story).unlink()
        self.assertEqual(self.history_lines(story), [])
        self.run_work('start', story)
        self.assertRegex(self.last_event(story), r'v2 started from backlog to wip$')

    def test_history_mention_in_prose_without_heading_does_not_crash_done(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        path, meta, body = work.records(self.root)[story]
        body = body.replace('- [ ]', '- [x]')
        # A literal prose mention of `## History` must not create or confuse a
        # history section, because transitions now record in a sidecar.
        body = body.rstrip('\n') + '\n\nMention `## History` in prose.\n'
        work.write(path, meta, body)
        self.run_work('assign', story, '--implementer', 'agent', '--reviewer', 'human')
        self.run_work('start', story)
        self.run_work('review', story)
        # Dry run then real acceptance must record exactly one accepted event and
        # leave the prose mention untouched.
        self.run_work('done', story, '--by', 'human', '--evidence', 'Reviewed', '--dry-run')
        self.assertEqual(sum(1 for e in self.history_lines(story) if ' accepted ' in e), 0)
        self.run_work('done', story, '--by', 'human', '--evidence', 'Reviewed')
        accepted = [e for e in self.history_lines(story) if ' accepted ' in e]
        self.assertEqual(len(accepted), 1)
        self.assertRegex(accepted[0], r'v2 accepted from review to implemented$')
        self.assertIn('Mention `## History` in prose.', work.records(self.root)[story][2])
        self.assertNotIn('## History', work.records(self.root)[story][2].splitlines())

    def test_default_show_omits_history_and_history_command_reports_it(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.run_work('start', story)
        self.run_work('review', story)
        self.run_work('start', story)
        shown = self.run_work('show', story)
        self.assertNotIn('## History', shown)
        self.assertNotIn('v2 started', shown)
        self.assertNotIn('v2 reviewed', shown)
        self.assertNotIn('v2 returned', shown)
        history = self.run_work('history', story)
        self.assertIn('v2\tcreated', history)
        self.assertIn('v2\tstarted', history)
        self.assertIn('v2\treviewed', history)
        self.assertIn('v2\treturned', history)
        # Default reads must not recolor or hide acceptance/handoff content.
        body = work.records(self.root)[story][2]
        self.assertIn('## Acceptance criteria', body)

    def test_legacy_inline_history_migrates_losslessly_on_next_write(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        path, meta, body = work.records(self.root)[story]
        # Simulate a pre-sidecar ticket: no sidecar, inline `## History` only.
        work._sidecar_path(path, meta['kind'], story).unlink()
        legacy = ('## History\n\n'
                  '2026-11-10T09:12:03.000Z v1 created to backlog\n\n'
                  '2026-11-10T09:15:42.123Z v9 started from backlog to wip\n\n'
                  'a malformed or truncated line\n')
        body = body.rstrip('\n') + '\n\n' + legacy
        work.write(path, meta, body)
        self.assertNotEqual(self.history_lines(story), [])
        self.run_work('start', story)
        after_body = work.records(self.root)[story][2]
        self.assertNotIn('## History', after_body.splitlines())
        sidecar = path.parent.parent / '.history' / f'.{story}.history'
        text = sidecar.read_text(encoding='utf-8')
        # Whole section is retained verbatim in a JSON envelope, not reparsed.
        fields = text.splitlines()[0].split('\t')
        self.assertEqual(fields[:5], ['', 'v2', 'legacy', '', ''])
        self.assertEqual(json.loads(fields[5]), legacy)
        self.assertEqual(text.splitlines()[-1].split('\t')[1:5],
                         ['v2', 'started', 'backlog', 'wip'])
        events = self.history_lines(story)
        self.assertRegex(events[0], r'v1 created to backlog$')
        self.assertRegex(events[-1], r'v2 started from backlog to wip$')

    def test_fault_injected_rename_rolls_back_sidecar_too(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        path, meta, body = work.records(self.root)[story]
        work.write(path, meta, body.replace('- [ ]', '- [x]'))
        self.run_work('assign', story, '--implementer', 'agent', '--reviewer', 'human')
        self.run_work('start', story)
        before = self.history_lines(story)
        sidecar_path = path.parent.parent / '.history' / f'.{story}.history'
        before_sidecar = sidecar_path.read_bytes()
        items = work.records(self.root)
        from unittest.mock import patch
        with patch.object(Path, 'rename', side_effect=OSError('injected')):
            with self.assertRaisesRegex(OSError, 'injected'):
                work.persist(self.root, items, story, dict(items[story][1], status='review'), items[story][2])
        self.assertEqual(self.history_lines(story), before)
        self.assertEqual(sidecar_path.read_bytes(), before_sidecar)

    def test_repeated_review_cycles_keep_ordered_sidecar_events(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        path, meta, body = work.records(self.root)[story]
        work.write(path, meta, body.replace('- [ ]', '- [x]'))
        self.run_work('assign', story, '--implementer', 'agent', '--reviewer', 'human')
        for _ in range(3):
            self.run_work('start', story)
            self.run_work('review', story)
        events = self.history_lines(story)
        # created + started/reviewed + two returned/reviewed cycles
        self.assertEqual(len(events), 7, events)
        self.assertRegex(events[-2], r'v2 returned from review to wip$')
        self.assertRegex(events[-1], r'v2 reviewed from wip to review$')

    def sidecar(self, identity):
        path, meta, _ = work.records(self.root)[identity]
        return work._sidecar_path(path, meta['kind'], identity)

    def board_bytes(self):
        return {p.relative_to(self.root): (p.read_bytes(), p.stat().st_mode & 0o777)
                for p in (self.root / '.work').rglob('*') if p.is_file()}

    def test_all_kinds_layout_and_bounded_reads_after_many_cycles(self):
        group = self.create('group')
        epic = self.create('epic', parent=group)
        story = self.create('story', parent=epic)
        task = self.create('task', parent=epic)
        items = work.records(self.root)
        self.assertEqual(self.sidecar(group).parent.parent, items[group][0].parent)
        self.assertEqual(self.sidecar(epic).parent.parent, items[epic][0].parent)
        for leaf in (story, task):
            self.assertEqual(self.sidecar(leaf).parent.parent, items[epic][0].parent)
        for identity in (group, epic, story, task):
            path, meta, body = work.records(self.root)[identity]
            body += '\n## Handoff\n\nKeep this implementation context.\n'
            work.write(path, meta, body)
            # Direct function calls avoid hundreds of CLI startups while testing
            # exactly the same persistence path with a growing event stream.
            for status in ['wip', *(['review', 'wip'] * 40)]:
                items = work.records(self.root)
                _, meta, body = items[identity]
                work.persist(self.root, items, identity, dict(meta, status=status), body)
            path, meta, after = work.records(self.root)[identity]
            self.assertEqual(after, body)
            self.assertNotIn('## History', path.read_text())
            shown = self.run_work('show', identity)
            self.assertIn('Keep this implementation context.', shown)
            self.assertLess(len(shown), len(body) + 650)
            self.assertEqual(len(self.sidecar(identity).read_text().splitlines()), 82)

    def test_tied_and_backward_clock_rows_remain_in_observation_order(self):
        epic = self.create('epic')
        task = self.create('task', parent=epic)
        stamps = ['2030-01-01T00:00:00.123Z', '2030-01-01T00:00:00.123Z',
                  '2020-01-01T00:00:00.000Z']
        for status, stamp in zip(('wip', 'review', 'wip'), stamps):
            items = work.records(self.root)
            _, meta, body = items[task]
            work.persist(self.root, items, task, dict(meta, status=status), body, timestamp=stamp)
        rows = [row.split('\t') for row in self.sidecar(task).read_text().splitlines()]
        self.assertTrue(all(len(row) == 6 for row in rows))
        self.assertEqual([row[0] for row in rows[1:]], stamps)
        self.assertEqual([row[2] for row in rows[1:]], ['started', 'reviewed', 'returned'])

    def test_legacy_envelopes_preserve_duplicates_tabs_unknowns_and_later_prose(self):
        epic = self.create('epic')
        task = self.create('task', parent=epic)
        path, meta, body = work.records(self.root)[task]
        original_sidecar = self.sidecar(task).read_bytes()
        legacy = ('## History\n\n'
                  '2026-11-10T09:12:03.000Z v1 created to backlog\n'
                  '2026-11-10T09:12:03.000Z v1 created to backlog\n'
                  '  unknown\tversion  and  spaces  \n\ntruncated from\n```\n\n')
        ending = '## History\nno newline or timestamp'
        prose = '## Handoff\n\nStill current.\n\n## Acceptance record\n\nEvidence stays.\n\n'
        work.write(path, meta, body + legacy + prose + ending)
        before = self.board_bytes()
        shown = self.run_work('show', task)
        self.assertIn('Still current.', shown)
        self.assertIn('Evidence stays.', shown)
        self.assertNotIn('truncated from', shown)
        # CLI helper strips leading whitespace; capture raw stdout for TSV.
        view = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root),
                               'history', task], capture_output=True, text=True, check=True).stdout
        rows = view.splitlines()
        self.assertEqual(json.loads(rows[0].split('\t')[5]), legacy)
        self.assertEqual(json.loads(rows[1].split('\t')[5]), ending)
        self.assertEqual(self.board_bytes(), before)
        self.run_work('start', task, '--dry-run')
        self.run_work('done', task, ok=False)
        self.assertEqual(self.board_bytes(), before)
        self.run_work('start', task)
        text = self.sidecar(task).read_text()
        self.assertTrue(text.startswith('\n'.join(rows[:2]) + '\n'))
        self.assertIn(original_sidecar.decode(), text)
        after = work.records(self.root)[task][2]
        self.assertEqual(after, body + prose)
        self.run_work('review', task)
        self.assertEqual(sum('\tlegacy\t' in line for line in self.sidecar(task).read_text().splitlines()), 2)

    def test_noop_ownership_and_dependency_do_not_write_or_migrate(self):
        epic = self.create('epic')
        task = self.create('task', parent=epic)
        self.run_work('assign', task, '--implementer', 'agent', '--reviewer', 'agent')
        path, meta, body = work.records(self.root)[task]
        work.write(path, meta, body + '\n## History\n\nunparsed history\n')
        before = self.board_bytes()
        self.run_work('assign', task, '--implementer', 'agent', '--reviewer', 'agent')
        self.run_work('depend', task, epic, '--remove')
        self.assertEqual(self.board_bytes(), before)

    def test_fenced_history_example_remains_prose(self):
        body = '# Title\n\n```markdown\n## History\nexample only\n```\n\n## Handoff\ncontext\n'
        self.assertEqual(work._split_inline_history(body), (body, []))

    def test_crlf_legacy_section_is_preserved_byte_for_byte(self):
        epic = self.create('epic')
        task = self.create('task', parent=epic)
        path, meta, body = work.records(self.root)[task]
        legacy = '## History\r\n\r\n  odd\trow  \r\nsame\r\nsame\r\n\r\n'
        prose = '## Handoff\r\n\r\nKeep CRLF prose.\r\n'
        work.write(path, meta, body + legacy + prose)
        self.assertEqual(work.read(path)[1], body + legacy + prose)
        self.run_work('start', task)
        row = self.sidecar(task).read_text().splitlines()[0]
        self.assertEqual(json.loads(row.split('\t')[5]).encode(), legacy.encode())
        self.assertTrue(work.records(self.root)[task][0].read_bytes().endswith(prose.encode()))

    def test_accepting_adopted_review_preserves_exact_legacy_endings(self):
        epic = self.create('epic')
        for newline in ('\n', '\r\n', '\r\n\n'):
            for ending in ('', '\n', '\n\n', ' \t', '\r\n', '\r'):
                with self.subTest(newline=repr(newline), ending=repr(ending)):
                    task = self.create('task', parent=epic)
                    path, meta, body = work.records(self.root)[task]
                    self.sidecar(task).unlink()
                    legacy = ('## History' + newline + newline +
                              'unknown\tmalformed legacy entry' + ending)
                    # Adopt an old review record, without running a new-toolkit
                    # transition that would migrate it before acceptance.
                    review = path.parent.parent / 'review' / path.name
                    review.parent.mkdir(exist_ok=True)
                    path.rename(review)
                    meta.update(status='review', reviewer='agent')
                    body = body.replace('- [ ]', '- [x]') + legacy
                    review.write_bytes(('---\n' + json.dumps(meta) + '\n---\n' + body).encode())
                    before = self.board_bytes()
                    original = self.run_work('history', task)
                    self.assertEqual(json.loads(original.split('\t')[5]), legacy)
                    self.run_work('done', task, '--by', 'agent', '--evidence', 'Reviewed', '--dry-run')
                    self.assertEqual(self.board_bytes(), before)
                    self.run_work('done', task, '--by', 'agent', '--evidence', 'Reviewed')
                    rows = self.run_work('history', task).splitlines()
                    self.assertEqual(rows[0], original)
                    self.assertEqual(json.loads(rows[0].split('\t')[5]).encode(), legacy.encode())
                    self.assertEqual(rows[1].split('\t')[2:5], ['accepted', 'review', 'implemented'])
                    shown = self.run_work('show', task)
                    self.assertIn('## Acceptance record', shown)
                    self.assertIn('agent: Reviewed', shown)
                    self.assertNotIn('unknown\tmalformed', shown)
                    self.run_work('reopen', task)
                    self.assertEqual(self.run_work('history', task).count('\tlegacy\t'), 1)

    def test_sidecar_and_history_directory_symlinks_are_refused_without_writes(self):
        epic = self.create('epic')
        task = self.create('task', parent=epic)
        sidecar = self.sidecar(task)
        outside = self.root / 'outside'
        outside.write_text('Do not modify me\n')
        sidecar.unlink()
        sidecar.symlink_to(outside)
        self.assertIn('symlink', self.run_work('start', task, ok=False))
        self.assertEqual(outside.read_text(), 'Do not modify me\n')
        sidecar.unlink()
        folder = sidecar.parent
        backup = folder.with_name('saved-history')
        folder.rename(backup)
        folder.symlink_to(backup, target_is_directory=True)
        before = outside.read_bytes()
        self.assertIn('symlink', self.run_work('start', task, ok=False))
        self.assertEqual(outside.read_bytes(), before)

    def test_ticket_write_failure_restores_exact_legacy_and_sidecar_modes(self):
        epic = self.create('epic')
        task = self.create('task', parent=epic)
        path, meta, body = work.records(self.root)[task]
        work.write(path, meta, body + '\n## History\nbad old row\n')
        path.chmod(0o640)
        self.sidecar(task).chmod(0o644)
        before = self.board_bytes()
        with patch.object(work, 'write', side_effect=OSError('ticket write failed')):
            with self.assertRaisesRegex(OSError, 'ticket write failed'):
                work.persist(self.root, work.records(self.root), task,
                             dict(meta, status='wip'), work.records(self.root)[task][2])
        self.assertEqual(self.board_bytes(), before)


class HistoryArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'feature "quoted" directory'
        self.root.mkdir()
        self.git('init', '-b', 'main')
        self.git('config', 'user.name', 'History Archive Test')
        self.git('config', 'user.email', 'history@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.git('config', 'core.hooksPath', '/dev/null')
        self.run_work('init')
        self.epic = self.run_work('create', 'epic', 'Archived feature')
        self.task = self.run_work('create', 'task', 'Archived change', '--parent', self.epic)
        path, meta, body = work.records(self.root)[self.epic]
        work.write(path, dict(meta, branch='feature/example', base_branch='main'), body)
        (self.root / 'app.txt').write_text('base\n')
        self.git('add', '.')
        self.git('commit', '-m', 'Base')
        self.base = self.git('rev-parse', 'HEAD')
        self.git('checkout', '-b', 'feature/example')

    def git(self, *args, ok=True):
        result = subprocess.run(['git', '-C', str(self.root), *args], capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip() if ok else result

    def run_work(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root), *args],
                                capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return (result.stdout.rstrip('\n') if args[0] == 'history' else result.stdout.strip()) if ok else result.stderr

    def approve(self, identity):
        path, meta, body = work.records(self.root)[identity]
        work.write(path, meta, body.replace('- [ ]', '- [x]'))
        self.run_work('assign', identity, '--implementer', 'agent', '--reviewer', 'agent')
        self.run_work('start', identity)
        self.run_work('review', identity)
        self.run_work('done', identity, '--by', 'agent', '--evidence', 'Reviewed archive fixture')

    def test_history_and_acceptance_evidence_survive_archive_and_reopen(self):
        self.approve(self.task)
        self.approve(self.epic)
        self.git('add', '.work')
        self.run_work('commit', self.epic)
        self.run_work('merge', self.epic)
        archive = work.archive_history(self.root, 'main')
        archived_task = archive[self.task]['content']
        archived_history = archive[self.task]['history']
        self.assertIn('## Acceptance record', archived_task)
        self.assertIn('Reviewed archive fixture', archived_task)
        # The archived record carries the sidecar; `archived` lives there, not in
        # the Markdown default read.
        self.assertNotIn('## History', archived_task)
        self.assertNotIn('\tarchived\t', archived_task)
        self.assertIn('archived', archived_history)
        self.assertIn('committed', archived_history)
        # Reopen from the base branch, where the live files were cleaned up.
        self.git('checkout', 'main')
        self.run_work('reopen', self.task)
        path, meta, body = work.records(self.root)[self.task]
        self.assertEqual(meta['status'], 'backlog')
        events = work.sidecar_history_lines(self.root, self.task)
        self.assertTrue(any('archived' in e for e in events), events)
        self.assertTrue(any('reopened' in e and 'to backlog' in e for e in events), events)
        self.assertIn('## Acceptance record', body)
        self.assertIn('Reviewed archive fixture', body)
        self.assertNotIn('## History', body)
        # Ancestor completed in the original integration is restored to WIP.
        self.assertEqual(work.records(self.root)[self.epic][1]['status'], 'wip')

    def test_base_only_clone_preserves_story_task_and_automatic_ancestor_history(self):
        story = self.run_work('create', 'story', 'Story', '--parent', self.epic)
        for identity in (story, self.task, self.epic):
            self.approve(identity)
        self.git('add', '.work')
        self.run_work('commit', self.epic)
        before = {}
        for i in (story, self.task, self.epic):
            path, meta, _ = work.records(self.root)[i]
            before[i] = work._sidecar_path(path, meta['kind'], i).read_text()
        self.run_work('merge', self.epic)
        clone = Path(self.tmp.name) / 'base only'
        self.git('clone', '--single-branch', '--branch', 'main', self.root.as_uri(), str(clone))
        self.root = clone
        self.assertNotIn('feature/example', self.git('branch', '-a'))
        for identity, original in before.items():
            shown = self.run_work('show', identity)
            self.assertNotIn('\tv2\t', shown)
            self.assertIn('Reviewed archive fixture', shown)
            history = self.run_work('history', identity)
            self.assertTrue(history.startswith(original))
            rows = [line.split('\t') for line in history.splitlines()]
            self.assertEqual(rows[-1][2:5], ['archived', 'done', ''])
        archived = self.run_work('history', story)
        self.run_work('reopen', story, '--dry-run')
        self.assertEqual(self.run_work('history', story), archived)
        self.run_work('reopen', story)
        for identity, to in ((story, 'backlog'), (self.epic, 'wip')):
            rows = self.run_work('history', identity).splitlines()
            self.assertEqual(rows[-1].split('\t')[2:5], ['reopened', 'done', to])
        self.assertEqual(self.run_work('history', self.task).splitlines()[-1].split('\t')[2], 'archived')

    def test_legacy_archived_markdown_is_authority_and_default_show_hides_log(self):
        self.approve(self.task)
        self.approve(self.epic)
        self.git('add', '.work')
        self.run_work('commit', self.epic)
        path, meta, body = work.records(self.root)[self.task]
        sidecar = work._sidecar_path(path, meta['kind'], self.task)
        sidecar.unlink()
        legacy = '## History\n\n2026-01-01T00:00:00.000Z v9 unknown\nbad row\n\n'
        work.write(path, meta, body + legacy + '## Handoff\n\nKeep archived prose.\n')
        self.git('add', '.work')
        self.git('commit', '-m', 'Legacy accepted snapshot')
        saved = path.read_bytes()
        self.git('rm', path.relative_to(self.root).as_posix())
        self.git('commit', '-m', 'Manual archive')
        self.assertEqual(work.archive_history(self.root)[self.task]['content'].encode(), saved)
        shown = self.run_work('show', self.task)
        self.assertNotIn('bad row', shown)
        self.assertIn('Keep archived prose.', shown)
        self.assertIn('Reviewed archive fixture', shown)
        output = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root),
                                 'history', self.task], capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(output.splitlines()[0].split('\t')[5]), legacy)
        self.run_work('reopen', self.task)
        path, _, body = work.records(self.root)[self.task]
        self.assertNotIn('## History', body)
        self.assertIn('Keep archived prose.', body)
        self.assertIn('Reviewed archive fixture', body)

    def assert_legacy_acceptance_integration(self, newline):
        self.git('checkout', 'main')
        path, meta, body = work.records(self.root)[self.task]
        work._sidecar_path(path, meta['kind'], self.task).unlink()
        legacy = ('## History' + newline + newline +
                  '2026-01-01T00:00:00.000Z v9 unknown' + newline +
                  'bad\trow  ' + newline + 'bad\trow  ' + newline + newline)
        trailing = '## History' + newline + 'malformed trailing entry \t'
        prose = '## Handoff' + newline + newline + 'Preserve this current handoff.' + newline
        review = path.parent.parent / 'review' / path.name
        review.parent.mkdir(exist_ok=True)
        path.rename(review)
        meta.update(status='review', reviewer='agent')
        body = body.replace('- [ ]', '- [x]').replace('\n', newline)
        review.write_bytes(('---' + newline + json.dumps(meta) + newline + '---' + newline +
                            body + legacy + prose + trailing).encode())
        self.git('add', '.work')
        self.git('commit', '-m', 'Adopt legacy review ticket')
        self.git('checkout', 'feature/example')
        self.git('merge', '--ff-only', 'main')

        def assert_history(expected_last):
            rows = [row.split('\t') for row in self.run_work('history', self.task).splitlines()]
            self.assertEqual([json.loads(row[5]).encode() for row in rows if row[2] == 'legacy'],
                             [legacy.encode(), trailing.encode()])
            self.assertEqual(rows[-1][2], expected_last)
            return rows

        assert_history('legacy')
        self.run_work('done', self.task, '--by', 'agent', '--evidence', 'Reviewed legacy fixture')
        assert_history('accepted')
        epic_path, epic_meta, epic_body = work.records(self.root)[self.epic]
        work.write(epic_path, epic_meta, epic_body.replace('\n', newline))
        self.approve(self.epic)
        self.git('add', '.work')
        self.run_work('commit', self.epic)
        committed_rows = assert_history('committed')
        self.run_work('check')
        self.run_work('merge', self.epic, '--dry-run')
        self.run_work('merge', self.epic)
        for flags in (('--dry-run',), ()):
            self.assertIn('already merged and cleaned',
                          self.run_work('merge', self.epic, *flags, ok=False))
        record = work.archive_history(self.root, 'main')[self.task]
        self.assertIn(prose.encode(), record['content'].encode())
        self.assertIn('Reviewed legacy fixture', record['content'])
        self.assertNotIn('## History', record['content'])
        # Read/reopen only from the final base, without any feature-branch refs.
        clone = Path(self.tmp.name) / 'legacy base only'
        self.git('clone', '--single-branch', '--branch', 'main', self.root.as_uri(), str(clone))
        self.root = clone
        archived_rows = assert_history('archived')
        self.assertEqual(archived_rows[:-1], committed_rows)
        self.assertIn('Preserve this current handoff.', self.run_work('show', self.task))
        self.run_work('reopen', self.task)
        reopened_rows = assert_history('reopened')
        self.assertEqual(reopened_rows[:-1], archived_rows)
        restored = work.records(self.root)[self.task][0].read_bytes()
        self.assertIn(prose.encode(), restored)
        self.assertIn(b'Reviewed legacy fixture', restored)
        self.run_work('check')

    def test_lf_legacy_acceptance_integration_archive_and_reopen(self):
        self.assert_legacy_acceptance_integration('\n')

    def test_crlf_legacy_acceptance_integration_archive_and_reopen(self):
        self.assert_legacy_acceptance_integration('\r\n')

    def test_mixed_legacy_acceptance_integration_archive_and_reopen(self):
        self.assert_legacy_acceptance_integration('\r\n\n')


if __name__ == '__main__':
    unittest.main()
