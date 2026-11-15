import importlib.util
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

from bash_completion import readline_completions, root_spellings

SOURCE = Path(__file__).resolve().parents[1]
SCRIPT = SOURCE / '.work' / 'tools' / 'work.py'
spec = importlib.util.spec_from_file_location('work', SCRIPT)
work = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work)


class CompletionTests(unittest.TestCase):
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

    def complete(self, words, cword=None, cwd=None):
        if cword is None:
            cword = len(words)
        return work.completion_candidates(words, cword, cwd or self.root)

    def test_subcommand_completion_lists_all_commands(self):
        self.assertEqual(sorted(self.complete([])), sorted(work.COMMANDS))

    def test_subcommand_prefix_filters_commands(self):
        self.assertEqual(self.complete(['li'], cword=0), ['list'])
        self.assertEqual(self.complete(['rev'], cword=0), ['review'])
        self.assertEqual(self.complete(['hist'], cword=0), ['history'])

    def test_history_suggests_all_live_kinds_without_reading_archive(self):
        group = self.create('group')
        epic = self.create('epic', parent=group)
        story = self.create('story', parent=epic)
        task = self.create('task', parent=epic)
        self.run_work('start', task)
        from unittest.mock import patch
        with patch.object(work, 'archive_history', side_effect=AssertionError('No keystroke archive scan')):
            self.assertEqual(set(self.complete(['history', ''])), {group, epic, story, task})

    def test_option_completion_for_command(self):
        self.assertIn('--dry-run', self.complete(['start', '--'], cword=2))
        # --root is global and is rejected after a subcommand.
        self.assertNotIn('--root', self.complete(['commit', '--'], cword=2))
        self.assertEqual(self.complete(['list', '--stat'], cword=1), ['--status'])

    def test_global_root_suggested_before_subcommand(self):
        self.assertIn('--root', self.complete(['--'], cword=0))

    def test_status_value_completion(self):
        self.assertEqual(sorted(self.complete(['list', '--status', ''], cword=3)),
                         sorted(work.STATES))

    def test_start_suggests_backlog_and_review(self):
        epic = self.create('epic')
        backlog = self.create('story', parent=epic)
        review = self.create('story', parent=epic)
        self.run_work('start', review)
        self.run_work('review', review)
        candidates = self.complete(['start', ''])
        self.assertIn(backlog, candidates)
        self.assertIn(review, candidates)

    def test_review_suggests_wip_only(self):
        epic = self.create('epic')
        wip = self.create('story', parent=epic)
        review = self.create('story', parent=epic)
        self.run_work('start', wip)
        self.run_work('start', review)
        self.run_work('review', review)
        candidates = self.complete(['review', ''])
        self.assertIn(wip, candidates)
        self.assertNotIn(review, candidates)

    def test_done_suggests_review_only(self):
        epic = self.create('epic')
        review = self.create('story', parent=epic)
        wip = self.create('story', parent=epic)
        self.run_work('start', review)
        self.run_work('review', review)
        self.run_work('start', wip)
        candidates = self.complete(['done', ''])
        self.assertIn(review, candidates)
        self.assertNotIn(wip, candidates)

    def test_create_parent_suggests_epics(self):
        epic = self.create('epic')
        group = self.create('group')
        candidates = self.complete(['create', 'story', 'Title', '--parent', ''])
        self.assertIn(epic, candidates)
        self.assertNotIn(group, candidates)

    def test_merge_suggests_groups_and_epics(self):
        group = self.create('group')
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        candidates = self.complete(['merge', ''])
        self.assertIn(group, candidates)
        self.assertIn(epic, candidates)
        self.assertNotIn(story, candidates)

    def test_commit_suggests_implemented_and_excludes_selected(self):
        epic = self.create('epic')
        s1 = self.create('story', 'One', parent=epic)
        s2 = self.create('story', 'Two', parent=epic)
        for identity in (s1, s2):
            self.run_work('assign', identity, '--implementer', 'agent', '--reviewer', 'human')
            self.run_work('start', identity)
            self.run_work('review', identity)
            path = self.root / self.run_work('show', identity).splitlines()[0]
            path.write_text(path.read_text().replace('- [ ]', '- [x]'))
            self.run_work('done', identity, '--by', 'human', '--evidence', 'ok')
        candidates = self.complete(['commit', ''])
        self.assertIn(s1, candidates)
        self.assertIn(s2, candidates)
        candidates = self.complete(['commit', s1, ''])
        self.assertNotIn(s1, candidates)
        self.assertIn(s2, candidates)

    def test_prefix_filters_candidates(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        task = self.create('task', parent=epic)
        candidates = self.complete(['start', 'S-'], cword=1)
        self.assertIn(story, candidates)
        self.assertNotIn(task, candidates)

    def test_nested_directory_discovers_nearest_board(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.run_work('start', story)
        nested = self.root / 'deep' / 'nested'
        nested.mkdir(parents=True)
        candidates = work.completion_candidates(['review', ''], 1, nested)
        self.assertIn(story, candidates)

    def test_explicit_root_overrides_cwd(self):
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        other_root = Path(other.name)
        subprocess.run([sys.executable, str(SCRIPT), '--root', str(other_root), 'init'],
                       capture_output=True, check=True)
        epic = self.run_work_other(other_root, 'create', 'epic', 'Other Epic')
        story = self.run_work_other(other_root, 'create', 'story', 'Other Story', '--parent', epic)
        self.run_work_other(other_root, 'start', story)
        candidates = work.completion_candidates(['--root', str(other_root), 'review', ''], 3, self.root)
        self.assertIn(story, candidates)

    def run_work_other(self, root, *args):
        result = subprocess.run([sys.executable, str(SCRIPT), '--root', str(root), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def test_quoted_path_in_tokens(self):
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        other_root = Path(other.name)
        subprocess.run([sys.executable, str(SCRIPT), '--root', str(other_root), 'init'],
                       capture_output=True, check=True)
        epic = self.run_work_other(other_root, 'create', 'epic', 'Other Epic')
        story = self.run_work_other(other_root, 'create', 'story', 'Other Story', '--parent', epic)
        self.run_work_other(other_root, 'start', story)
        # Already-dequoted token-level API input; readline coverage is below.
        candidates = work.completion_candidates(['--root', str(other_root), 'review', ''], 3, self.root)
        self.assertIn(story, candidates)

    def test_move_between_completion_attempts_refreshes_suggestions(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.run_work('start', story)
        self.assertIn(story, self.complete(['review', '']))
        self.run_work('review', story)
        self.assertNotIn(story, self.complete(['review', '']))
        self.assertIn(story, self.complete(['done', '']))

    def test_missing_board_returns_empty_and_is_quiet(self):
        empty = tempfile.TemporaryDirectory()
        self.addCleanup(empty.cleanup)
        candidates = work.completion_candidates(['review', ''], 1, Path(empty.name))
        self.assertEqual(candidates, [])

    def test_completion_does_not_append_history(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.run_work('start', story)
        before = self.run_work('show', story)
        work.completion_candidates(['review', story], 1, self.root)
        after = self.run_work('show', story)
        self.assertEqual(before, after)

    def test_completion_script_contains_complete_registration(self):
        script = work.COMPLETION_SCRIPT.format(cmd='work', exe='/abs/work')
        self.assertIn('_work_complete', script)
        self.assertIn('complete -F _work_complete work', script)
        self.assertIn('/abs/work', script)
        self.assertIn('local line="${COMP_LINE:0:COMP_POINT}"', script)
        self.assertIn('--line "$line"', script)

    def test_literal_shell_lexer_preserves_boundaries_and_removes_quotes_once(self):
        cases = {
            "work --root=a:=b review S-": ['work', '--root=a:=b', 'review', 'S-'],
            "work --root a : = b review S-": ['work', '--root', 'a', ':', '=', 'b', 'review', 'S-'],
            r"""work --root=ab" c":'d=e'\ f review S-""":
                ['work', '--root=ab c:d=e f', 'review', 'S-'],
            r"""work --root "a'\\b:\$c" review """:
                ['work', '--root', "a'\\b:$c", 'review', ''],
            "work --root '' review S-": ['work', '--root', '', 'review', 'S-'],
            "work --root '=' review S-": ['work', '--root', '=', 'review', 'S-'],
        }
        for line, expected in cases.items():
            with self.subTest(line=line):
                self.assertEqual(work._shell_completion_words(line), expected)
        for syntax in ('$(touch INJECTED)', '`touch INJECTED`', '$HOME', '"$HOME"',
                       '~', '*', '{a,b}', 'a;work', 'a|work', 'a>file', '# comment',
                       "'unfinished", 'unfinished\\'):
            line = f'work --root {syntax} review S-'
            with self.subTest(syntax=syntax):
                self.assertEqual(work.completion_line_candidates(line, self.root), [])

    def test_create_suggests_fixed_kind_values(self):
        self.assertEqual(self.complete(['create', 'st'], cword=1), ['story'])
        self.assertEqual(self.complete(['create', 'e'], cword=1), ['epic'])

    def test_boolean_option_before_id_does_not_suppress_completion(self):
        epic = self.create('epic')
        story = self.create('story', parent=epic)
        self.run_work('start', story)
        candidates = self.complete(['review', '--dry-run', 'S-'], cword=2)
        self.assertIn(story, candidates)

    def test_global_root_not_suggested_as_subcommand_option(self):
        candidates = self.complete(['review', '--'], cword=1)
        self.assertNotIn('--root', candidates)
        self.assertIn('--dry-run', candidates)

    def test_completion_subcommand_suggested(self):
        candidates = self.complete(['com'], cword=0)
        self.assertIn('completion', candidates)

    def test_create_epic_parent_suggests_groups(self):
        group = self.create('group')
        epic = self.create('epic')
        candidates = self.complete(['create', 'epic', 'Title', '--parent', ''], cword=4)
        self.assertIn(group, candidates)
        self.assertNotIn(epic, candidates)

    def test_create_story_parent_suggests_epics(self):
        group = self.create('group')
        epic = self.create('epic')
        candidates = self.complete(['create', 'story', 'Title', '--parent', ''], cword=4)
        self.assertIn(epic, candidates)
        self.assertNotIn(group, candidates)

    def test_create_group_parent_suggests_nothing(self):
        group = self.create('group')
        epic = self.create('epic')
        candidates = self.complete(['create', 'group', 'Title', '--parent', ''], cword=4)
        self.assertEqual(candidates, [])

    def test_quoted_root_path_with_spaces_via_generated_bash_function(self):
        other = tempfile.mkdtemp(prefix='board with spaces ')
        self.addCleanup(shutil.rmtree, other)
        other_root = Path(other)
        subprocess.run([str(SOURCE / 'work'), '--root', str(other_root), 'init'],
                       capture_output=True, check=True)
        epic = self.run_work_other(other_root, 'create', 'epic', 'Other Epic')
        story = self.run_work_other(other_root, 'create', 'story', 'Other Story', '--parent', epic)
        self.run_work_other(other_root, 'start', story)
        # Generate the completion script using the absolute executable path.
        script = subprocess.run([str(SOURCE / 'work'), 'completion', 'work'],
                                capture_output=True, text=True, check=True).stdout
        script_path = Path(self.tmp.name) / 'completion.bash'
        script_path.write_text(script, encoding='utf-8')
        # Supply a raw shell line as real Bash does (the PTY matrix is below).
        line = f'work --root {shlex.quote(str(other_root))} review '
        driver = f'''\
source {shlex.quote(str(script_path))}
COMP_WORDS=(work '--root' '"{str(other_root)}"' review '')
COMP_CWORD=4
COMP_LINE={shlex.quote(line)}
COMP_POINT={len(os.fsencode(line))}
_work_complete
printf '%s\\n' "${{COMPREPLY[@]}}"
'''
        result = subprocess.run(['bash', '-c', driver], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(story, result.stdout.splitlines())

    def test_readline_explicit_roots_select_only_the_requested_board(self):
        # Real Tab, not a manually constructed/dequoted COMP_WORDS array.
        # Keep a different WIP story in the current board to detect fallback.
        epic = self.create('epic')
        wrong_story = self.create('story', parent=epic)
        self.run_work('start', wrong_story)
        for installed in (False, True):
            with self.subTest(installed=installed):
                if installed:
                    project = self.root / 'installed'
                    project.mkdir()
                    subprocess.run([str(SOURCE / 'work'), 'install', str(project)],
                                   capture_output=True, check=True)
                    exe = project / '.workkit/work'
                else:
                    exe = SOURCE / 'work'
                other = self.root / ('selected board ' + str(installed) +
                                     r""" =:;'"\ $(touch INJECTED)`touch INJECTED`;&|<>*?[]{}""")
                other.mkdir()
                self.run_work_other(other, 'init')
                other_epic = self.run_work_other(other, 'create', 'epic', 'Selected')
                story = self.run_work_other(other, 'create', 'story', 'Selected',
                                            '--parent', other_epic)
                self.run_work_other(other, 'start', story)
                text = str(other)
                quoted = [
                    shlex.quote(text),
                    '"' + re.sub(r'([\\\"$`])', r'\\\1', text) + '"',
                    re.sub(r'([^a-zA-Z0-9_./-])', r'\\\1', text),
                ]
                lines = [f'work --root{separator}{path} review S-'
                         for separator in (' ', '=') for path in quoted]
                before = self.board_bytes()
                for result in readline_completions(exe, self.root, lines):
                    self.assertIn('=', result['wordbreaks'])
                    self.assertEqual(result['replies'], [story], result)
                    self.assertEqual(result['line'], result['input'][:-2] + story + ' ', result)
                    self.assertNotIn(wrong_story, result['line'])
                    if '--root=' in result['input']:
                        self.assertEqual(result['words'][1:3], ['--root', '='], result)
                self.assertEqual(self.board_bytes(), before)
                self.assertFalse((self.root / 'INJECTED').exists())
                # Invalid explicit roots (even under an existing ancestor board)
                # must not silently select the current/ancestor board.
                invalid = [other / 'missing', other / 'file', self.root / '$(touch INJECTED)']
                (other / 'file').write_text('Not a directory')
                lines = [f'work --root{separator}{shlex.quote(str(path))} review S-'
                         for separator in (' ', '=') for path in invalid]
                lines += ["work --root='' review S-", 'work --root "" review S-']
                before = self.board_bytes()
                for result in readline_completions(exe, self.root, lines):
                    self.assertEqual(result['replies'], [], result)
                    self.assertEqual(result['line'], result['input'], result)
                self.assertEqual(self.board_bytes(), before)
                self.assertFalse((self.root / 'INJECTED').exists())

    def board_bytes(self):
        return {str(path.relative_to(self.root)): (path.stat().st_mode, path.read_bytes())
                for path in self.root.rglob('*') if path.is_file() and not path.is_symlink()}

    def test_readline_root_internal_wordbreaks_preserve_argument_boundaries(self):
        prefix = self.root / 'punctuation-prefix'
        prefix.mkdir()
        self.run_work_other(prefix, 'init')
        epic = self.run_work_other(prefix, 'create', 'epic', 'Wrong prefix board')
        wrong = self.run_work_other(prefix, 'create', 'story', 'Wrong', '--parent', epic)
        self.run_work_other(prefix, 'start', wrong)
        selected = {}
        for suffix in (':selected', '=selected', ':=:==selected', ':space é=quote\'"\\end'):
            path = Path(str(prefix) + suffix)
            path.mkdir()
            self.run_work_other(path, 'init')
            epic = self.run_work_other(path, 'create', 'epic', 'Selected')
            story = self.run_work_other(path, 'create', 'story', 'Selected', '--parent', epic)
            self.run_work_other(path, 'start', story)
            selected[path] = story
        missing = [Path(str(prefix) + suffix)
                   for suffix in (':missing', '=missing', ':=:==missing', ':missing space=é')]
        for installed in (False, True):
            exe = SOURCE / 'work'
            if installed:
                project = self.root / 'installed'
                project.mkdir()
                subprocess.run([str(exe), 'install', str(project)],
                               capture_output=True, check=True)
                exe = project / '.workkit/work'
            lines, expected = [], []
            for path in [*selected, *missing]:
                for spelling in [path, Path(os.path.relpath(path, prefix))]:
                    for token in root_spellings(spelling):
                        for separator in (' ', '='):
                            lines.append(f'work --root{separator}{token} review S-')
                            expected.append([selected[path]] if path in selected else [])
            before = self.board_bytes()
            results = readline_completions(exe, prefix, lines)
            for result, replies in zip(results, expected):
                with self.subTest(installed=installed, line=result['input']):
                    self.assertIn(':', result['wordbreaks'])
                    self.assertIn('=', result['wordbreaks'])
                    self.assertEqual(result['replies'], replies, result)
                    edited = result['input'][:-2] + replies[0] + ' ' if replies else result['input']
                    self.assertEqual(result['line'], edited, result)
                    self.assertNotIn(wrong, result['line'])
            self.assertEqual(self.board_bytes(), before)

    def test_readline_cursor_uses_bash_locale_indexing_not_python_byte_offsets(self):
        other = self.root / 'é:root=selected'
        other.mkdir()
        self.run_work_other(other, 'init')
        epic = self.run_work_other(other, 'create', 'epic', 'Selected')
        story = self.run_work_other(other, 'create', 'story', 'Selected', '--parent', epic)
        self.run_work_other(other, 'start', story)
        prefix = f'work --root={other} review S-'
        suffix = ' --dry-run'
        for locale in ('C', 'C.UTF-8'):
            env = dict(os.environ, LC_ALL=locale)
            for result in readline_completions(SOURCE / 'work', self.root,
                                               [(prefix + suffix, len(prefix))], env):
                with self.subTest(locale=locale):
                    point = len(os.fsencode(prefix)) if locale == 'C' else len(prefix)
                    self.assertEqual(result['point'], point, result)
                    self.assertEqual(result['comp_line'], prefix + suffix, result)
                    self.assertEqual(result['replies'], [story], result)
                    self.assertEqual(result['line'], prefix[:-2] + story + suffix, result)

    def test_setup_completion_snippet_uses_absolute_executable(self):
        result = subprocess.run([str(SOURCE / 'work'), 'setup', '--completion'],
                                capture_output=True, text=True, cwd=str(SOURCE.parent))
        self.assertEqual(result.returncode, 0, result.stderr)
        snippet = result.stdout.strip().splitlines()[2].strip()
        self.assertTrue(snippet.startswith('eval "$('))
        # The executable in the snippet must be absolute so startup files work
        # from unrelated directories.
        exe = snippet.split(' completion ')[0].split('eval "$(')[1]
        self.assertTrue(Path(exe).is_absolute(), exe)

    def test_path_setup_completion_registers_work_command(self):
        bin_dir = Path(self.tmp.name) / 'bin'
        bin_dir.mkdir()
        command = bin_dir / 'work'
        command.symlink_to(SOURCE / 'work')
        # Run setup --completion via PATH from an unrelated directory.
        env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ.get('PATH', ''))
        unrelated = Path(self.tmp.name) / 'unrelated'
        unrelated.mkdir()
        result = subprocess.run(['work', 'setup', '--completion'],
                                capture_output=True, text=True, cwd=str(unrelated), env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.strip().splitlines()
        snippet = lines[2].strip()
        self.assertIn('work completion work', snippet)
        # Evaluating the snippet from the unrelated directory must register
        # completion for the `work` command and produce a spec.
        driver = f'eval {shlex.quote(snippet)} && complete -p work'
        eval_result = subprocess.run(['bash', '-c', driver],
                                     capture_output=True, text=True, cwd=str(unrelated), env=env)
        self.assertEqual(eval_result.returncode, 0, eval_result.stderr)
        self.assertIn('complete -F _work_complete work', eval_result.stdout)

    def test_installed_project_setup_completion_uses_absolute_executable(self):
        project = Path(self.tmp.name) / 'installed_project'
        project.mkdir()
        (project / 'AGENTS.md').write_text('<!-- worktree-tickets -->\n', encoding='utf-8')
        subprocess.run([sys.executable, str(SCRIPT), 'install', str(project)],
                       capture_output=True, check=True)
        self.assertTrue((project / '.workkit' / 'work').exists())
        unrelated = Path(self.tmp.name) / 'unrelated'
        unrelated.mkdir()
        result = subprocess.run([str(project / '.workkit' / 'work'), 'setup', '--completion'],
                                capture_output=True, text=True, cwd=str(unrelated))
        self.assertEqual(result.returncode, 0, result.stderr)
        snippet = result.stdout.strip().splitlines()[2].strip()
        self.assertTrue(snippet.startswith('eval "$('))
        # Parse eval "$({exe} completion {cmd})" robustly.
        inner = snippet[len('eval "$('):-2].strip()
        parts = shlex.split(inner)
        self.assertEqual(parts[1], 'completion')
        self.assertTrue(Path(parts[0]).is_absolute(), parts[0])
        self.assertEqual(parts[0], str(project / '.workkit' / 'work'))


if __name__ == '__main__':
    unittest.main()
