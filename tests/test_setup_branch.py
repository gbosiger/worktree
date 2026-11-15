"""Branch setup on start: create/check out a branch for a backlog epic or group."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
SCRIPT = SOURCE / '.work' / 'tools' / 'work.py'
spec = importlib.util.spec_from_file_location('work_setup_branch', SCRIPT)
work = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work)


class SetupBranchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'project'
        self.root.mkdir()
        self.git('init', '-b', 'main')
        self.git('config', 'user.name', 'Setup Branch Test')
        self.git('config', 'user.email', 'setup@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.run_work('init')

    def git(self, *args, ok=True, root=None):
        result = subprocess.run(
            ['git', '-C', str(root or self.root), *args],
            capture_output=True, text=True,
            env=dict(os.environ, GIT_CONFIG_NOSYSTEM='1'))
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip() if ok else result

    def run_work(self, *args, ok=True, root=None):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), '--root', str(root or self.root), *args],
            capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr or result.stdout)
        return (result.stdout if ok else result.stderr).strip()

    def create(self, kind, title='Example', parent=None):
        args = ['create', kind, title]
        if parent:
            args += ['--parent', parent]
        return self.run_work(*args)

    def edit(self, identity, **changes):
        path, meta, body = work.records(self.root)[identity]
        work.write(path, dict(meta, **changes), body)

    def current_branch(self):
        return self.git('symbolic-ref', '--short', 'HEAD')

    def commit_board(self, message='Board'):
        self.git('add', '.')
        self.git('commit', '-m', message)

    def board_files(self):
        return {str(p.relative_to(self.root)): p.read_bytes()
                for p in (self.root / '.work').rglob('*') if p.is_file()}

    def history_lines(self, identity):
        return work.sidecar_history_lines(self.root, identity)

    def test_standalone_epic_preview_proposes_default_base_and_changes_nothing(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        board_before = self.board_files()
        head_before = self.git('rev-parse', 'HEAD')
        refs_before = self.git('show-ref')
        output = self.run_work('start', epic, '--setup-branch', '--dry-run')
        self.assertIn(f'{epic}: backlog -> wip', output)
        self.assertIn(f'Branch: feature/{epic}-search', output)
        self.assertIn('Base: main', output)
        self.assertIn('Metadata writes: branch, base_branch', output)
        self.assertEqual(self.board_files(), board_before)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head_before)
        self.assertEqual(self.git('show-ref'), refs_before)
        self.assertEqual(len(self.history_lines(epic)), 1)  # created only
        self.assertNotIn('started', '\n'.join(self.history_lines(epic)))
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_standalone_group_proposes_feature_branch_and_starts(self):
        group = self.create('group', 'Release')
        self.commit_board()
        output = self.run_work('start', group, '--setup-branch')
        self.assertIn(f'Created feature/{group}-release', output)
        self.assertEqual(self.current_branch(), f'feature/{group}-release')
        path, meta, body = work.records(self.root)[group]
        self.assertEqual(meta['status'], 'wip')
        self.assertEqual(meta['branch'], f'feature/{group}-release')
        self.assertEqual(meta['base_branch'], 'main')
        self.run_work('check')

    def test_group_and_two_sibling_epics_start_on_distinct_branches(self):
        group = self.create('group', 'Release')
        search = self.create('epic', 'Search', parent=group)
        filters = self.create('epic', 'Filters', parent=group)
        self.edit(group, branch='release/next', base_branch='main')
        self.commit_board()
        self.git('branch', 'release/next')
        self.git('checkout', 'release/next')

        # The group already sits on its recorded branch: reuse it, don't switch.
        output = self.run_work('start', group, '--setup-branch')
        self.assertIn('Already on release/next', output)
        self.assertEqual(self.current_branch(), 'release/next')
        gpath, gmeta, _ = work.records(self.root)[group]
        self.assertEqual(gmeta['status'], 'wip')
        self.assertEqual(gmeta['branch'], 'release/next')
        self.assertEqual(gmeta['base_branch'], 'main')
        self.assertEqual(work.records(self.root)[search][1]['status'], 'backlog')
        self.assertEqual(work.records(self.root)[filters][1]['status'], 'backlog')
        self.assertRegex(self.history_lines(group)[-1], r'v2 started from backlog to wip$')
        self.git('add', '.work')
        self.git('commit', '-m', 'Group started')

        # Preview the first epic's proposal on the group's recorded branch.
        preview = self.run_work('start', search, '--setup-branch', '--dry-run')
        self.assertIn(f'Branch: feature/{search}-search', preview)
        self.assertIn('Base: release/next', preview)

        self.run_work('start', search, '--setup-branch')
        self.assertEqual(self.current_branch(), f'feature/{search}-search')
        spath, smeta, _ = work.records(self.root)[search]
        self.assertEqual(smeta['status'], 'wip')
        self.assertEqual(smeta['branch'], f'feature/{search}-search')
        self.assertEqual(smeta['base_branch'], 'release/next')
        # Starting one leaves its sibling and the WIP group alone.
        self.assertEqual(work.records(self.root)[filters][1]['status'], 'backlog')
        self.assertEqual(work.records(self.root)[group][1]['status'], 'wip')
        self.git('add', '.work')
        self.git('commit', '-m', 'Search started')

        # The sibling remains backlog on the release branch and can start from
        # the same recorded branch on its own distinct branch.
        self.git('checkout', 'release/next')
        self.assertEqual(work.records(self.root)[search][1]['status'], 'backlog')
        self.assertEqual(work.records(self.root)[filters][1]['status'], 'backlog')
        self.run_work('start', filters, '--setup-branch')
        self.assertEqual(self.current_branch(), f'feature/{filters}-filters')
        fpath, fmeta, _ = work.records(self.root)[filters]
        self.assertEqual(fmeta['status'], 'wip')
        self.assertEqual(fmeta['branch'], f'feature/{filters}-filters')
        self.assertEqual(fmeta['base_branch'], 'release/next')
        self.assertNotEqual(smeta['branch'], fmeta['branch'])
        self.run_work('check')

    def test_existing_branch_reused_at_its_tip(self):
        group = self.create('group', 'Release')
        epic = self.create('epic', 'Search', parent=group)
        branch = f'feature/{epic}-search'
        self.edit(group, branch='release/next', base_branch='main')
        self.edit(epic, branch=branch, base_branch='release/next')
        self.commit_board()
        self.git('branch', 'release/next')
        self.git('checkout', 'release/next')
        self.run_work('start', group)
        self.git('add', '.work')
        self.git('commit', '-m', 'Group started')
        # Build an existing branch at a distinct tip.
        self.git('checkout', '-b', branch)
        (self.root / 'marker.txt').write_text('marker\n')
        self.git('add', 'marker.txt')
        self.git('commit', '-m', 'Epic branch tip')
        tip = self.git('rev-parse', 'HEAD')
        self.git('checkout', 'release/next')

        output = self.run_work('start', epic, '--setup-branch')
        self.assertIn(f'Checked out {branch}', output)
        self.assertEqual(self.current_branch(), branch)
        self.assertEqual(self.git('rev-parse', 'HEAD'), tip)  # not reset to base
        self.assertEqual((self.root / 'marker.txt').read_text(), 'marker\n')
        path, meta, body = work.records(self.root)[epic]
        self.assertEqual(meta['status'], 'wip')
        self.assertEqual(meta['branch'], branch)
        self.assertEqual(meta['base_branch'], 'release/next')

    def test_other_worktree_conflict_leaves_epic_in_backlog(self):
        group = self.create('group', 'Release')
        epic = self.create('epic', 'Search', parent=group)
        branch = f'feature/{epic}-search'
        self.edit(group, branch='release/next', base_branch='main')
        self.edit(epic, branch=branch, base_branch='release/next')
        self.commit_board()
        self.git('branch', 'release/next')
        self.git('checkout', 'release/next')
        self.run_work('start', group)
        self.git('add', '.work')
        self.git('commit', '-m', 'Group started')
        self.git('branch', branch)
        other = Path(self.temp.name) / 'other'
        self.git('worktree', 'add', str(other), branch)
        self.addCleanup(self.git, 'worktree', 'remove', '--force', '--', str(other), ok=False)
        board_before = self.board_files()
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('already checked out', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')
        self.assertEqual(self.board_files(), board_before)

    def test_plain_start_moves_ticket_without_switching_branches(self):
        epic = self.create('epic', 'Search')
        branch = f'feature/{epic}-search'
        self.edit(epic, branch=branch, base_branch='main')
        self.commit_board()
        self.run_work('start', epic)  # no --setup-branch
        self.assertEqual(self.current_branch(), 'main')
        self.assertEqual(self.git('branch', '--list', branch), '')
        path, meta, body = work.records(self.root)[epic]
        self.assertEqual(meta['status'], 'wip')
        self.assertEqual(meta['branch'], branch)  # recorded value untouched

    def test_leaf_and_non_backlog_rejected(self):
        epic = self.create('epic', 'Epic')
        story = self.create('story', 'Story', parent=epic)
        self.assertIn('backlog epics and groups',
                      self.run_work('start', story, '--setup-branch', ok=False))
        self.run_work('start', epic)
        self.assertIn('only backlog items are eligible',
                      self.run_work('start', epic, '--setup-branch', ok=False))
        self.assertEqual(work.records(self.root)[story][1]['status'], 'backlog')

    def test_dirty_working_tree_refuses(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        (self.root / 'dirty.txt').write_text('x\n')
        board_before = self.board_files()
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('working tree has changes', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')
        self.assertEqual(self.board_files(), board_before)

    def test_detached_head_refuses(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        self.git('checkout', '--detach')
        board_before = self.board_files()
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('detached HEAD', output)
        self.assertEqual(self.board_files(), board_before)

    def test_missing_base_refuses(self):
        epic = self.create('epic', 'Search')
        self.edit(epic, branch=f'feature/{epic}-search', base_branch='absent')
        self.commit_board()
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('Missing base branch', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_non_git_repository_refuses(self):
        plain = Path(self.temp.name) / 'nongit'
        plain.mkdir()
        self.run_work('init', root=plain)
        epic = self.run_work('create', 'epic', 'Search', root=plain)
        output = self.run_work('start', epic, '--setup-branch', ok=False, root=plain)
        self.assertIn('not a Git repository', output)
        self.assertEqual(work.records(plain)[epic][1]['status'], 'backlog')

    def test_missing_group_branch_refuses(self):
        group = self.create('group', 'Release')
        epic = self.create('epic', 'Search', parent=group)
        self.run_work('start', group)  # group -> wip, branch stays unset
        self.commit_board()
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('has no recorded branch', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_blocked_dependency_refuses(self):
        group = self.create('group', 'Release')
        dep = self.create('epic', 'Prerequisite', parent=group)
        epic = self.create('epic', 'Search', parent=group)
        self.edit(group, branch='release/next', base_branch='main')
        self.run_work('start', group)
        self.run_work('depend', epic, dep)
        self.commit_board()
        self.git('branch', 'release/next')
        self.git('checkout', 'release/next')
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('unfinished dependency', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_blocked_ancestor_refuses(self):
        group = self.create('group', 'Release')
        epic = self.create('epic', 'Search', parent=group)
        self.edit(group, branch='release/next', base_branch='main')
        self.run_work('start', group)
        self.run_work('review', group)
        self.commit_board()
        self.git('branch', 'release/next')
        self.git('checkout', 'release/next')
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('parent group', output)
        self.assertIn('not WIP', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_default_branch_is_actual_not_hardcoded_main(self):
        repo = Path(self.temp.name) / 'trunkrepo'
        repo.mkdir()
        self.git('init', '-b', 'trunk', root=repo)
        self.git('config', 'user.name', 'Trunk Test', root=repo)
        self.git('config', 'user.email', 'trunk@example.invalid', root=repo)
        self.git('config', 'commit.gpgsign', 'false', root=repo)
        self.run_work('init', root=repo)
        epic = self.run_work('create', 'epic', 'Search', root=repo)
        self.git('add', '.', root=repo)
        self.git('commit', '-m', 'Base', root=repo)
        output = self.run_work('start', epic, '--setup-branch', '--dry-run', root=repo)
        self.assertIn('Base: trunk', output)
        self.assertNotIn('Base: main', output)

    def test_ambiguous_default_branch_refuses(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        self.git('branch', 'master')  # both main and master now exist locally
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('both main and master', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_refusal_and_dry_run_append_no_history(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        self.assertEqual(len(self.history_lines(epic)), 1)
        (self.root / 'dirty.txt').write_text('x\n')
        self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertEqual(len(self.history_lines(epic)), 1)
        (self.root / 'dirty.txt').unlink()
        self.run_work('start', epic, '--setup-branch', '--dry-run')
        self.assertEqual(len(self.history_lines(epic)), 1)
        self.assertNotIn('started', '\n'.join(self.history_lines(epic)))

    def test_switch_then_write_failure_reports_partial_result_and_recovery(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        args = SimpleNamespace(id=epic, dry_run=False)
        items = work.records(self.root)
        archives = work.Archives(self.root)
        with patch.object(work, 'persist', side_effect=OSError('injected write failure')):
            with self.assertRaisesRegex(ValueError, 'Safe recovery'):
                work.setup_branch_start(self.root, items, args, archives)
        # The checkout succeeded (partial Git result) but the board did not move.
        self.assertEqual(self.current_branch(), f'feature/{epic}-search')
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')
        self.assertIsNone(work.records(self.root)[epic][1].get('branch'))

    def _grouped_fixture(self):
        """Commit a WIP group and backlog epic, then check out release/next."""
        group = self.create('group', 'Release')
        epic = self.create('epic', 'Search', parent=group)
        self.edit(group, branch='release/next', base_branch='main')
        self.edit(epic, branch='feature/search', base_branch='release/next')
        self.run_work('start', group)
        self.commit_board()
        self.git('branch', 'release/next')
        self.git('checkout', 'release/next')
        return group, epic

    def test_recheck_target_parent_status_after_checkout(self):
        group, epic = self._grouped_fixture()
        self.git('checkout', '-b', 'feature/search')
        self.run_work('review', group)  # group -> review only on the target branch
        self.commit_board('Target group is in review')
        self.git('checkout', 'release/next')
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('not WIP', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_recheck_target_parent_dependency_after_checkout(self):
        group, epic = self._grouped_fixture()
        self.git('checkout', '-b', 'feature/search')
        dep = self.create('epic', 'Prerequisite')
        self.commit_board('Add prerequisite')
        self.run_work('depend', group, dep)
        self.commit_board('Target group dependency')
        self.git('checkout', 'release/next')
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('unfinished dependency', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_preserve_target_recorded_targets(self):
        epic = self.create('epic', 'Search')
        self.edit(epic, branch='feature/search', base_branch='main')
        self.commit_board()
        self.git('branch', 'otherbase')
        self.git('checkout', '-b', 'feature/search')
        self.edit(epic, branch='feature/elsewhere', base_branch='otherbase')
        self.commit_board('Target records a different setup')
        self.git('checkout', 'main')
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('refusing to overwrite', output)
        # The target branch keeps its own recorded targets; the setup was refused.
        self.git('checkout', 'feature/search')
        path, meta, _ = work.records(self.root)[epic]
        self.assertEqual(meta['branch'], 'feature/elsewhere')
        self.assertEqual(meta['base_branch'], 'otherbase')
        self.assertEqual(meta['status'], 'backlog')
        self.git('checkout', 'main')

    def test_explicit_child_base_does_not_bypass_missing_group_branch(self):
        group = self.create('group', 'Release')
        epic = self.create('epic', 'Search', parent=group)
        self.edit(group, branch='release/missing', base_branch='main')
        self.edit(epic, branch='feature/search', base_branch='main')
        self.run_work('start', group)
        self.commit_board()
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('does not exist locally', output)
        self.assertEqual(self.current_branch(), 'main')
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_remote_default_preferred_over_init_default(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        self.git('config', 'init.defaultBranch', 'main')
        self.git('branch', 'trunk')
        self.git('update-ref', 'refs/remotes/origin/trunk', 'HEAD')
        self.git('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/trunk')
        output = self.run_work('start', epic, '--setup-branch', '--dry-run')
        self.assertIn('Base: trunk', output)
        self.assertNotIn('Base: main', output)

    def test_remote_default_missing_local_ref_refuses_not_substitutes(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        self.git('config', 'init.defaultBranch', 'main')
        # origin records trunk as the actual default, but no local trunk exists.
        self.git('update-ref', 'refs/remotes/origin/trunk', 'HEAD')
        self.git('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/trunk')
        board_before = self.board_files()
        head_before = self.git('rev-parse', 'HEAD')
        refs_before = self.git('show-ref')
        history_before = self.history_lines(epic)

        dry = self.run_work('start', epic, '--setup-branch', '--dry-run', ok=False)
        self.assertIn('trunk', dry)
        self.assertIn('no local branch', dry)
        self.assertNotIn('Base: main', dry)

        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('no local branch', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')
        self.assertEqual(self.board_files(), board_before)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head_before)
        self.assertEqual(self.git('show-ref'), refs_before)
        self.assertEqual(self.history_lines(epic), history_before)

    def test_init_default_missing_local_ref_refuses_not_substitutes(self):
        repo = Path(self.temp.name) / 'cfgrepo'
        repo.mkdir()
        self.git('init', '-b', 'master', root=repo)
        self.git('config', 'user.name', 'Cfg Test', root=repo)
        self.git('config', 'user.email', 'cfg@example.invalid', root=repo)
        self.git('config', 'commit.gpgsign', 'false', root=repo)
        self.run_work('init', root=repo)
        epic = self.run_work('create', 'epic', 'Search', root=repo)
        self.git('add', '.', root=repo)
        self.git('commit', '-m', 'Base', root=repo)
        # The repository's own config names a default with no local branch.
        self.git('config', 'init.defaultBranch', 'trunk', root=repo)
        output = self.run_work('start', epic, '--setup-branch', ok=False, root=repo)
        self.assertIn('trunk', output)
        self.assertIn('no local branch', output)
        self.assertEqual(work.records(repo)[epic][1]['status'], 'backlog')
        # No fallback to the lone master branch, and no checkout was made.
        self.assertEqual(self.git('symbolic-ref', '--short', 'HEAD', root=repo), 'master')

    def test_post_checkout_hook_failure_reports_actual_partial_result(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        hook = self.root / '.git/hooks/post-checkout'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        branch = f'feature/{epic}-search'
        self.assertEqual(self.current_branch(), branch)  # Git switched despite the hook
        self.assertIn('Safe recovery', output)
        self.assertIn('main', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')
        self.assertIsNone(work.records(self.root)[epic][1].get('branch'))

    def test_detached_head_after_failed_checkout_reports_change_and_recovery(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        branch = f'feature/{epic}-search'
        hook = self.root / '.git/hooks/post-checkout'
        hook.write_text(
            '#!/bin/sh\n'
            'git update-ref --no-deref HEAD "$(git rev-parse HEAD)"\n'
            'exit 1\n'
        )
        hook.chmod(0o755)
        head_before = self.git('rev-parse', 'HEAD')
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('detached HEAD', output)
        self.assertIn('Safe recovery', output)
        self.assertIn('main', output)
        self.assertIn('newly created', output)
        self.assertIn(branch, output)
        # HEAD is actually detached, not on main, and the branch ref was created.
        self.assertNotEqual(self.git('symbolic-ref', '--quiet', 'HEAD', ok=False).returncode, 0)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head_before)
        self.git('show-ref', '--verify', '--quiet', f'refs/heads/{branch}')
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')
        self.assertIsNone(work.records(self.root)[epic][1].get('branch'))

    def _deleting_hook_fixture(self, preexisting):
        """Backlog epic whose proposed branch is (optionally) pre-created,
        with a post-checkout hook that repoints HEAD back to main and deletes
        the target ref, then exits nonzero. Returns (root, epic, branch,
        output)."""
        root = Path(self.temp.name) / f'deleting-{preexisting}'
        root.mkdir()
        self.git('init', '-b', 'main', root=root)
        self.git('config', 'user.name', 'Setup Branch Test', root=root)
        self.git('config', 'user.email', 'setup@example.invalid', root=root)
        self.git('config', 'commit.gpgsign', 'false', root=root)
        self.run_work('init', root=root)
        epic = self.run_work('create', 'epic', 'Search', root=root)
        self.git('add', '.', root=root)
        self.git('commit', '-m', 'Board', root=root)
        branch = f'feature/{epic}-search'
        if preexisting:
            self.git('branch', branch, root=root)
        hook = root / '.git/hooks/post-checkout'
        hook.write_text('#!/bin/sh\n'
                        'git symbolic-ref HEAD refs/heads/main\n'
                        f'git update-ref -d refs/heads/{branch}\n'
                        'exit 1\n')
        hook.chmod(0o755)
        output = self.run_work('start', epic, '--setup-branch', ok=False, root=root)
        return root, epic, branch, output

    def test_pre_existing_ref_deleted_by_hook_reports_absence_not_retention(self):
        """A pre-existing target ref a failing hook deletes must be reported as
        absent, never 'retained', from the observed after-state."""
        root, epic, branch, output = self._deleting_hook_fixture(preexisting=True)
        self.assertEqual(self.git('symbolic-ref', '--short', 'HEAD', root=root), 'main')
        self.assertEqual(self.git('show-ref', '--verify', '--quiet',
                                  f'refs/heads/{branch}', ok=False, root=root).returncode, 1)
        self.assertIn('already existed before this command', output)
        self.assertIn('no longer exists', output)
        self.assertNotIn('retained', output)
        self.assertNotIn('still exists', output)
        self.assertNotIn('newly created', output)
        self.assertIn('Safe recovery', output)
        self.assertIn('git checkout main', output)
        self.assertEqual(work.records(root)[epic][1]['status'], 'backlog')
        self.assertIsNone(work.records(root)[epic][1].get('branch'))

    def test_new_ref_deleted_by_hook_reports_absence(self):
        """A target ref created then deleted by a failing hook ends absent and
        is reported from the after-state, not as created or retained."""
        root, epic, branch, output = self._deleting_hook_fixture(preexisting=False)
        self.assertEqual(self.git('symbolic-ref', '--short', 'HEAD', root=root), 'main')
        self.assertEqual(self.git('show-ref', '--verify', '--quiet',
                                  f'refs/heads/{branch}', ok=False, root=root).returncode, 1)
        self.assertIn('does not exist', output)
        self.assertNotIn('newly created', output)
        self.assertNotIn('already existed before', output)
        self.assertIn('Safe recovery', output)
        self.assertEqual(work.records(root)[epic][1]['status'], 'backlog')
        self.assertIsNone(work.records(root)[epic][1].get('branch'))

    def test_after_inspection_error_reports_uncertain_existence(self):
        """When the target ref cannot be inspected after a failure, report that
        existence is uncertain instead of claiming created/absent/retained."""
        epic = self.create('epic', 'Search')
        self.commit_board()
        hook = self.root / '.git/hooks/post-checkout'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        args = SimpleNamespace(id=epic, dry_run=False)
        items = work.records(self.root)
        archives = work.Archives(self.root)
        with patch.object(work, '_branch_ref_presence', return_value='error'):
            with self.assertRaises(ValueError) as cm:
                work.setup_branch_start(self.root, items, args, archives)
        msg = str(cm.exception)
        self.assertIn('could not be inspected afterward', msg)
        self.assertIn('uncertain', msg)
        self.assertNotIn('newly created', msg)
        self.assertNotIn('already existed before', msg)
        self.assertIn('Safe recovery', msg)
        # Git still switched despite the inspection failure; the board did not.
        self.assertEqual(self.current_branch(), f'feature/{epic}-search')
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')
        self.assertIsNone(work.records(self.root)[epic][1].get('branch'))

    def _scenario(self, end_on, preexisting):
        """Build a fresh repo with a clean backlog epic, optionally pre-create the
        proposed target branch, install a failing post-checkout hook, and run the
        setup. Returns root, epic, branch, and the CLI error output.

        `end_on` chooses where HEAD is left when the hook runs: 'source' resets
        HEAD to the source branch, 'target' leaves Git's own checkout in place,
        'detached' detaches HEAD at the current tip, and 'other' repoints HEAD at
        a third branch. Each exits nonzero so the checkout command reports
        failure after the mutation already ran.
        """
        root = Path(self.temp.name) / f'repo-{end_on}-{preexisting}'
        root.mkdir()
        self.git('init', '-b', 'main', root=root)
        self.git('config', 'user.name', 'Setup Branch Test', root=root)
        self.git('config', 'user.email', 'setup@example.invalid', root=root)
        self.git('config', 'commit.gpgsign', 'false', root=root)
        self.run_work('init', root=root)
        epic = self.run_work('create', 'epic', 'Search', root=root)
        self.git('add', '.', root=root)
        self.git('commit', '-m', 'Board', root=root)
        branch = f'feature/{epic}-search'
        if preexisting:
            self.git('branch', branch, root=root)
        if end_on == 'other':
            self.git('branch', 'other', root=root)
        hook = root / '.git/hooks/post-checkout'
        if end_on == 'source':
            hook.write_text('#!/bin/sh\n'
                            'git symbolic-ref HEAD refs/heads/main\n'
                            'exit 1\n')
        elif end_on == 'target':
            hook.write_text('#!/bin/sh\nexit 1\n')
        elif end_on == 'detached':
            hook.write_text('#!/bin/sh\n'
                            'git update-ref --no-deref HEAD "$(git rev-parse HEAD)"\n'
                            'exit 1\n')
        elif end_on == 'other':
            hook.write_text('#!/bin/sh\n'
                            'git symbolic-ref HEAD refs/heads/other\n'
                            'exit 1\n')
        else:
            raise AssertionError(f'unknown end_on {end_on!r}')
        hook.chmod(0o755)
        output = self.run_work('start', epic, '--setup-branch', ok=False, root=root)
        return root, epic, branch, output

    def test_hook_reporting_matrix_new_vs_existing_targets(self):
        """Report the observed result for every new/pre-existing target crossed
        with a hook that ends on source, target, detached, or another branch,
        without ever inferring creation from HEAD alone or claiming no mutation
        happened."""
        cases = [
            # (end_on, preexisting, expected_head_on, expect_newly_created)
            ('source', False, 'main', True),
            ('source', True, 'main', False),
            ('target', False, None, True),   # None = on the proposed branch
            ('target', True, None, False),
            ('detached', False, 'detached', True),
            ('detached', True, 'detached', False),
            ('other', False, 'other', True),
            ('other', True, 'other', False),
        ]
        for end_on, preexisting, expected_head, expect_new in cases:
            with self.subTest(end_on=end_on, preexisting=preexisting):
                root, epic, branch, output = self._scenario(end_on, preexisting)
                branch_ref = f'refs/heads/{branch}'
                if expected_head == 'detached':
                    self.assertNotEqual(self.git('symbolic-ref', '--quiet', 'HEAD', ok=False, root=root).returncode, 0)
                elif expected_head is None:
                    self.assertEqual(self.git('symbolic-ref', '--short', 'HEAD', root=root), branch)
                else:
                    self.assertEqual(self.git('symbolic-ref', '--short', 'HEAD', root=root), expected_head)
                self.git('show-ref', '--verify', '--quiet', branch_ref, root=root)
                self.assertIn('Safe recovery', output)
                self.assertIn('git checkout main', output)
                self.assertNotIn('No Git checkout was made', output)
                if expect_new:
                    self.assertIn('newly created', output)
                    self.assertNotIn('already existed before', output)
                else:
                    self.assertIn('already existed before', output)
                    self.assertNotIn('newly created', output)
                if end_on == 'source':
                    self.assertIn('checkout was attempted', output)
                if end_on == 'target':
                    self.assertIn('target branch', output)
                if end_on == 'detached':
                    self.assertIn('detached HEAD', output)
                if end_on == 'other':
                    self.assertIn('unexpected branch', output)
                self.assertEqual(work.records(root)[epic][1]['status'], 'backlog')
                self.assertIsNone(work.records(root)[epic][1].get('branch'))

    def test_unknown_head_after_failure_reports_uncertainty_and_safe_recovery(self):
        epic = self.create('epic', 'Search')
        self.commit_board()
        hook = self.root / '.git/hooks/post-checkout'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        args = SimpleNamespace(id=epic, dry_run=False)
        items = work.records(self.root)
        archives = work.Archives(self.root)
        with patch.object(work, '_current_head_state', return_value=None):
            with self.assertRaisesRegex(ValueError, r'uncertain.*Safe recovery'):
                work.setup_branch_start(self.root, items, args, archives)
        # Git switched despite the inspection failure, and the board was not touched.
        self.assertEqual(self.current_branch(), f'feature/{epic}-search')
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')
        self.assertIsNone(work.records(self.root)[epic][1].get('branch'))

    def test_failed_status_inspection_is_not_treated_as_clean(self):
        epic = self.create('epic', 'Search')
        self.edit(epic, branch='main', base_branch='main')
        self.commit_board()
        (self.root / '.git/index').write_bytes(b'invalid index')
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('could not inspect the working tree', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_option_like_branch_cannot_detach_head(self):
        epic = self.create('epic', 'Search')
        self.edit(epic, branch='--detach', base_branch='main')
        self.commit_board()
        self.git('update-ref', 'refs/heads/--detach', 'HEAD')
        output = self.run_work('start', epic, '--setup-branch', ok=False)
        self.assertIn('must not start with', output)
        self.assertEqual(work.records(self.root)[epic][1]['status'], 'backlog')

    def test_option_completion_includes_setup_branch(self):
        candidates = work.completion_candidates(['start', '--'], 2, self.root)
        self.assertIn('--setup-branch', candidates)
        self.assertIn('--dry-run', candidates)
        self.assertEqual(work.completion_candidates(['start', '--setu'], 1, self.root),
                         ['--setup-branch'])


if __name__ == '__main__':
    unittest.main()
