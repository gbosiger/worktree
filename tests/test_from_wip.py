import importlib.util
import io
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
SCRIPT = SOURCE / '.work' / 'tools' / 'work.py'
spec = importlib.util.spec_from_file_location('work_from_wip', SCRIPT)
work = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work)


class FromWipTests(unittest.TestCase):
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
            return result.stdout.strip()
        return result.stderr.strip()

    def create(self, kind, title='Example', parent=None):
        args = ['create', kind, title]
        if parent:
            args += ['--parent', parent]
        return self.run_work(*args)

    def prepare(self, identity, reviewer='human', check=True):
        path, meta, body = work.records(self.root)[identity]
        if check:
            body = body.replace('- [ ]', '- [x]')
            work.write(path, meta, body)
        self.run_work('assign', identity, '--implementer', 'agent', '--reviewer', reviewer)
        self.run_work('start', identity)

    def history_lines(self, identity):
        return work.sidecar_history_lines(self.root, identity)

    def test_ordinary_done_refuses_wip(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.prepare(story)
        error = self.run_work('done', story, '--by', 'human', '--evidence', 'ok', ok=False)
        self.assertIn('Cannot accept a WIP ticket', error)
        self.assertEqual(work.records(self.root)[story][1]['status'], 'wip')

    def test_from_wip_prompt_warns_and_requires_exact_id(self):
        epic = self.create('epic')
        story = self.create('story', 'Find titles', parent=epic)
        self.prepare(story)
        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch('builtins.input', return_value=story):
            stderr = io.StringIO()
            stdout = io.StringIO()
            with patch('sys.stderr', stderr), patch('sys.stdout', stdout):
                work.transition(self.root, work.records(self.root),
                                self._args(story, by='human', evidence='Reviewed', from_wip=True))
        err = stderr.getvalue()
        self.assertIn(story, err)
        self.assertIn('Find titles', err)
        self.assertIn('skipping the review handoff', err)
        self.assertIn('Type the ticket ID to confirm', err)
        self.assertEqual(work.records(self.root)[story][1]['status'], 'implemented')

    def test_empty_or_wrong_input_leaves_ticket_unchanged(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.prepare(story)
        for answer in ('', 'wrong-id'):
            with self.subTest(answer=answer):
                with patch.object(sys.stdin, 'isatty', return_value=True), \
                     patch('builtins.input', return_value=answer):
                    stderr = io.StringIO()
                    with patch('sys.stderr', stderr):
                        work.transition(self.root, work.records(self.root),
                                        self._args(story, by='human', evidence='ok', from_wip=True))
                self.assertEqual(work.records(self.root)[story][1]['status'], 'wip')
                self.assertIn('unchanged', stderr.getvalue())

    def test_eof_leaves_ticket_unchanged(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.prepare(story)
        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch('builtins.input', side_effect=EOFError):
            stderr = io.StringIO()
            with patch('sys.stderr', stderr):
                work.transition(self.root, work.records(self.root),
                                self._args(story, by='human', evidence='ok', from_wip=True))
        self.assertEqual(work.records(self.root)[story][1]['status'], 'wip')

    def test_noninteractive_refuses_without_hanging(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.prepare(story)
        with patch.object(sys.stdin, 'isatty', return_value=False):
            with self.assertRaisesRegex(ValueError, 'interactive terminal'):
                work.transition(self.root, work.records(self.root),
                                self._args(story, by='human', evidence='ok', from_wip=True))
        self.assertEqual(work.records(self.root)[story][1]['status'], 'wip')

    def test_mismatched_reviewer_blocks_after_confirmation(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.prepare(story, reviewer='human')
        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch('builtins.input', return_value=story):
            with self.assertRaisesRegex(ValueError, 'recorded reviewer'):
                work.transition(self.root, work.records(self.root),
                                self._args(story, by='agent', evidence='ok', from_wip=True))
        self.assertEqual(work.records(self.root)[story][1]['status'], 'wip')

    def test_missing_evidence_blocks(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.prepare(story)
        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch('builtins.input', return_value=story):
            with self.assertRaisesRegex(ValueError, '--by REVIEWER and --evidence'):
                work.transition(self.root, work.records(self.root),
                                self._args(story, by='human', evidence='', from_wip=True))
        self.assertEqual(work.records(self.root)[story][1]['status'], 'wip')

    def test_ticket_change_during_confirmation_blocks(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.prepare(story)

        def move_to_review_and_answer(_prompt=''):
            items = work.records(self.root)
            path, meta, body = items[story]
            work.persist(self.root, items, story, dict(meta, status='review'), body)
            return story

        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch('builtins.input', side_effect=move_to_review_and_answer):
            with self.assertRaisesRegex(ValueError, 'changed status during confirmation'):
                work.transition(self.root, work.records(self.root),
                                self._args(story, by='human', evidence='ok', from_wip=True))
        self.assertEqual(work.records(self.root)[story][1]['status'], 'review')

    def test_successful_from_wip_records_evidence_and_history(self):
        epic = self.create('epic')
        story = self.create('story', 'Direct accept', parent=epic)
        self.prepare(story)
        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch('builtins.input', return_value=story):
            work.transition(self.root, work.records(self.root),
                            self._args(story, by='human', evidence='Reviewed directly from WIP',
                                       from_wip=True))
        path, meta, body = work.records(self.root)[story]
        self.assertEqual(meta['status'], 'implemented')
        self.assertIn('## Acceptance record', body)
        self.assertIn('Reviewed directly from WIP', body)
        self.assertRegex(self.history_lines(story)[-1],
                         r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z v2 accepted from wip to implemented$')
        self.run_work('check')

    def test_from_wip_uncompleted_dependency_blocks(self):
        epic = self.create('epic')
        first = self.create('story', 'First', parent=epic)
        second = self.create('story', 'Second', parent=epic)
        self.prepare(second)
        self.run_work('depend', second, first)
        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch('builtins.input', return_value=second):
            with self.assertRaisesRegex(ValueError, 'Unfinished dependencies'):
                work.transition(self.root, work.records(self.root),
                                self._args(second, by='human', evidence='ok', from_wip=True))

    def test_unchecked_criteria_blocks(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.prepare(story, check=False)
        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch('builtins.input', return_value=story):
            with self.assertRaisesRegex(ValueError, 'Unchecked'):
                work.transition(self.root, work.records(self.root),
                                self._args(story, by='human', evidence='ok', from_wip=True))

    def test_from_wip_only_for_stories_and_tasks(self):
        epic = self.create('epic')
        self.prepare(epic)
        with self.assertRaisesRegex(ValueError, 'only available for stories and tasks'):
            work.transition(self.root, work.records(self.root),
                            self._args(epic, by='human', evidence='ok', from_wip=True))

    def test_dry_run_writes_nothing_and_describes_confirmation(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.prepare(story)
        before = work.records(self.root)[story][0].read_bytes()
        stdout = io.StringIO()
        with patch('sys.stdout', stdout):
            work.transition(self.root, work.records(self.root),
                            self._args(story, by='human', evidence='ok', from_wip=True, dry_run=True))
        self.assertEqual(work.records(self.root)[story][0].read_bytes(), before)
        self.assertEqual(work.records(self.root)[story][1]['status'], 'wip')
        self.assertEqual(len(self.history_lines(story)), 2)
        self.assertIn('wip -> implemented', stdout.getvalue())

    def test_completion_ordinary_done_suggests_review(self):
        epic = self.create('epic')
        review = self.create('story', 'Review', parent=epic)
        wip = self.create('story', 'Wip', parent=epic)
        self.run_work('start', review)
        self.run_work('review', review)
        self.run_work('start', wip)
        candidates = work.completion_candidates(['done', ''], 1, self.root)
        self.assertIn(review, candidates)
        self.assertNotIn(wip, candidates)

    def test_completion_from_wip_suggests_wip_stories_and_tasks(self):
        epic = self.create('epic')
        review = self.create('story', 'Review', parent=epic)
        wip_story = self.create('story', 'Wip story', parent=epic)
        wip_task = self.create('task', 'Wip task', parent=epic)
        wip_epic = self.create('epic', 'Wip epic')
        self.run_work('start', review)
        self.run_work('review', review)
        self.run_work('start', wip_story)
        self.run_work('start', wip_task)
        self.run_work('start', wip_epic)
        candidates = work.completion_candidates(['done', '--from-wip', ''], 2, self.root)
        self.assertIn(wip_story, candidates)
        self.assertIn(wip_task, candidates)
        self.assertNotIn(review, candidates)
        self.assertNotIn(wip_epic, candidates)

    def test_completion_done_from_wip_option_is_suggested(self):
        candidates = work.completion_candidates(['done', '--'], 1, self.root)
        self.assertIn('--from-wip', candidates)

    def test_completion_other_commands_do_not_suggest_from_wip(self):
        for command in ('start', 'review', 'reopen', 'commit'):
            with self.subTest(command=command):
                candidates = work.completion_candidates([command, '--'], 1, self.root)
                self.assertNotIn('--from-wip', candidates)

    def _args(self, identity, by=None, evidence=None, from_wip=False, dry_run=False):
        class Args:
            pass
        args = Args()
        args.command = 'done'
        args.id = identity
        args.by = by
        args.evidence = evidence
        args.from_wip = from_wip
        args.dry_run = dry_run
        return args


if __name__ == '__main__':
    unittest.main()
