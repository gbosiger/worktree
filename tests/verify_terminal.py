"""Repeatable public-CLI terminal lab; no Git writes in the toolkit checkout.

Run from any directory: python3 /path/to/toolkit/tests/verify_terminal.py
Artifacts are retained in a new /tmp/opencode/terminal-* directory.
"""
import hashlib
import json
import os
from pathlib import Path
import pty
import re
import select
import shlex
import subprocess
import tempfile
import time

from bash_completion import readline_completions, root_spellings

SOURCE = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def files(root):
    """Byte/mode snapshot, including hidden history and Git index/refs/objects."""
    return {str(p.relative_to(root)): (p.stat().st_mode, hashlib.sha256(p.read_bytes()).hexdigest())
            for p in root.rglob('*') if p.is_file() and not p.is_symlink()}


class Lab:
    def __init__(self, directory):
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        home = directory / 'home'
        home.mkdir()
        self.env = dict(os.environ, HOME=str(home), GIT_CONFIG_NOSYSTEM='1',
                        GIT_CONFIG_GLOBAL='/dev/null', GIT_OPTIONAL_LOCKS='0',
                        GIT_TERMINAL_PROMPT='0')
        # Never inherit a caller's Git repository/index or Bash startup injection.
        for key in list(self.env):
            if key.startswith('GIT_') and key not in {
                    'GIT_CONFIG_NOSYSTEM', 'GIT_CONFIG_GLOBAL',
                    'GIT_OPTIONAL_LOCKS', 'GIT_TERMINAL_PROMPT'}:
                del self.env[key]
        for key in ('BASH_ENV', 'ENV', 'CDPATH'):
            self.env.pop(key, None)
        self.log = directory / 'commands.jsonl'

    def record(self, cwd, argv, code, stdout, stderr=''):
        with self.log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(dict(cwd=str(cwd), argv=list(map(str, argv)),
                                         code=code, stdout=stdout, stderr=stderr)) + '\n')

    def run(self, cwd, *argv, ok=True, env=None):
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env or self.env,
                                stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, timeout=120)
        self.record(cwd, argv, result.returncode, result.stdout, result.stderr)
        require((result.returncode == 0) == ok,
                f'{shlex.join(list(map(str, argv)))}: {result.stdout}\n{result.stderr}')
        return result.stdout if ok else result.stderr

    def git(self, root, *args):
        return self.run(root, 'git', *args).strip()

    def work(self, exe, root, *args, ok=True):
        output = self.run(root, exe, '--root', root, *args, ok=ok)
        return output.rstrip('\n') if args[0] == 'history' else output.strip()

    def repository(self, name, installed):
        root = self.directory / name
        root.mkdir()
        self.git(root, 'init', '-b', 'main')
        self.git(root, 'config', 'user.name', 'Terminal Lab')
        self.git(root, 'config', 'user.email', 'terminal-lab@example.invalid')
        self.git(root, 'config', 'commit.gpgsign', 'false')
        hooks = self.directory / 'empty-hooks'
        hooks.mkdir(exist_ok=True)
        self.git(root, 'config', 'core.hooksPath', str(hooks))
        exe = SOURCE / 'work'
        if installed:
            (root / 'AGENTS.md').write_text('Local instructions stay.\n', encoding='utf-8')
            self.run(root, exe, 'install', root)
            exe = root / '.workkit/work'
            require((root / 'AGENTS.md').read_text().startswith('Local instructions stay.\n'),
                    'installer lost project instructions')
            for folder in ('.agents/skills', '.opencode/commands'):
                for link in (root / folder).iterdir():
                    require(link.is_symlink() and not os.path.isabs(os.readlink(link))
                            and link.exists(), f'invalid installed link: {link}')
        else:
            self.work(exe, root, 'init')
        return root, exe

    def commit(self, root, message):
        self.git(root, 'add', '.')
        self.git(root, 'commit', '-m', message)

    def create(self, exe, root, kind, title, parent=None):
        args = ('--parent', parent) if parent else ()
        identity = self.work(exe, root, 'create', kind, title, *args)
        self.work(exe, root, 'assign', identity,
                  '--implementer', 'lab-author', '--reviewer', 'lab-reviewer')
        return identity

    def path(self, exe, root, identity):
        return root / self.work(exe, root, 'show', identity).splitlines()[0]

    def check_criterion(self, exe, root, identity):
        # Only freshly created synthetic fixtures, never real acceptance evidence.
        path = self.path(exe, root, identity)
        text = path.read_text()
        start = text.index('## Acceptance criteria')
        end = text.find('\n## ', start + 1)
        section = text[start:end if end != -1 else len(text)]
        require('- [ ]' in section, 'fixture has no unchecked criterion')
        path.write_text(text.replace(section, '## Acceptance criteria\n\n'
                                     '- [x] Synthetic terminal mechanics checked by the lab.\n'))

    def status(self, exe, root, identity):
        text = self.work(exe, root, 'show', identity)
        return json.loads(text.split('---', 2)[1])['status']

    def preview(self, exe, root, *args):
        before = files(root)
        output = self.work(exe, root, *args, '--dry-run')
        require(files(root) == before, f'dry run changed bytes/modes: {args}')
        return output

    def finish(self, exe, root, identity):
        self.check_criterion(exe, root, identity)
        self.work(exe, root, 'review', identity)
        self.work(exe, root, 'done', identity, '--by', 'lab-reviewer',
                  '--evidence', 'Synthetic lab assertions passed; not a real project review.')

    def pty_accept(self, exe, root, identity, answer):
        """Real CLI with TTY stdin; wait for the warning/prompt before answering."""
        argv = [str(exe), '--root', str(root), 'done', identity, '--from-wip',
                '--by', 'lab-reviewer', '--evidence', 'Synthetic PTY lab check']
        master, slave = pty.openpty()
        output = b''
        try:
            process = subprocess.Popen(argv, cwd=root, env=self.env,
                                       stdin=slave, stdout=slave, stderr=slave)
            os.close(slave)
            slave = None
            deadline = time.monotonic() + 30
            sent = False
            while time.monotonic() < deadline:
                if select.select([master], [], [], 0.1)[0]:
                    try:
                        chunk = os.read(master, 65536)
                    except OSError:
                        break
                    if not chunk:
                        break
                    output += chunk
                    if b'Type the ticket ID to confirm' in output and not sent:
                        os.write(master, b'\x04' if answer is None else (answer + '\n').encode())
                        sent = True
                elif process.poll() is not None:
                    break
            if time.monotonic() >= deadline and process.poll() is None:
                process.kill()
            code = process.wait(timeout=5)
            text = output.decode(errors='replace')
            self.record(root, argv, code, text)
            require(sent and code == 0 and identity in text
                    and 'skipping the review handoff' in text, text)
            return text
        finally:
            os.close(master)
            if slave is not None:
                os.close(slave)

    def completion(self, exe, cwd, words):
        # Supplementary function-level probes; quote argv into a literal line.
        script = '''set -eu
exe=$1
COMP_LINE=$2
COMP_POINT=$3
shift 3
eval "$("$exe" completion work)"
COMP_WORDS=(work "$@")
COMP_CWORD=$((${#COMP_WORDS[@]} - 1))
_work_complete
printf '%s\\n' "${COMPREPLY[@]}"
'''
        line = shlex.join(['work', *words])
        return self.run(cwd, 'bash', '--noprofile', '--norc', '-c', script,
                        'terminal-completion', exe, line, len(os.fsencode(line)), *words).split()

    def readline(self, exe, cwd, *lines):
        results = readline_completions(exe, cwd, lines, self.env)
        self.record(cwd, ['Bash readline Tab', exe, *lines], 0, json.dumps(results))
        require(all('=' in result['wordbreaks'] for result in results),
                'readline probe lost default equals word break')
        return results

    def punctuation_roots(self, exe):
        # No spaces in the prefix: this must exercise *unquoted* word breaks,
        # with a real board at the truncated prefix to expose wrong-board IDs.
        prefix = self.directory / 'punctuation-prefix'
        prefix.mkdir()
        self.work(exe, prefix, 'init')
        epic = self.create(exe, prefix, 'epic', 'Wrong prefix')
        wrong = self.create(exe, prefix, 'story', 'Wrong prefix story', epic)
        self.work(exe, prefix, 'start', wrong)
        selected = {}
        for suffix in (':selected', '=selected', ':=:==selected', ':space é=quote\'"\\end'):
            path = Path(str(prefix) + suffix)
            path.mkdir()
            self.work(exe, path, 'init')
            epic = self.create(exe, path, 'epic', 'Selected')
            story = self.create(exe, path, 'story', 'Selected story', epic)
            self.work(exe, path, 'start', story)
            selected[path] = story
        missing = [Path(str(prefix) + suffix)
                   for suffix in (':missing', '=missing', ':=:==missing', ':missing space=é')]
        lines, expected = [], []
        for path in [*selected, *missing]:
            for spelling in (path, Path(os.path.relpath(path, prefix))):
                for token in root_spellings(spelling):
                    for separator in (' ', '='):
                        lines.append(f'work --root{separator}{token} review S-')
                        expected.append([selected[path]] if path in selected else [])
        before = files(self.directory)
        for result, replies in zip(self.readline(exe, prefix, *lines), expected):
            require(result['replies'] == replies, f'word-break root selected wrong board: {result}')
            edited = result['input'][:-2] + replies[0] + ' ' if replies else result['input']
            require(result['line'] == edited and wrong not in result['line'],
                    f'word-break root inserted wrong ID: {result}')
        # The lab log is the only expected write, outside every fixture board.
        after = files(self.directory)
        before.pop('commands.jsonl')
        after.pop('commands.jsonl')
        require(after == before, 'punctuation completion changed fixture bytes/modes')

    def terminal(self, installed):
        root, exe = self.repository('installed project' if installed else 'checkout board', installed)
        self.punctuation_roots(exe)
        w = lambda *args, **kw: self.work(exe, root, *args, **kw)
        epic = self.create(exe, root, 'epic', 'Terminal history')
        story = self.create(exe, root, 'story', 'Ordinary review', epic)
        task = self.create(exe, root, 'task', 'Confirmed direct review', epic)
        self.commit(root, f'Prepare terminal fixtures [{epic}]')
        self.preview(exe, root, 'start', epic, '--setup-branch')
        w('start', epic, '--setup-branch')
        branch = self.git(root, 'branch', '--show-current')
        story_history = w('history', story)
        require('started' not in story_history, 'container move changed descendant history')
        self.commit(root, f'Start history epic [{epic}]')

        # Setup emits instructions only; use its exact snippets in isolated Bash.
        bashrc = Path(self.env['HOME']) / '.bashrc'
        bashrc.write_text('# Keep this startup file unchanged.\n')
        before_setup = files(Path(self.env['HOME']))
        enable = self.run(root, exe, 'setup', '--completion')
        disable = self.run(root, exe, 'setup', '--disable-completion')
        snippet = enable.splitlines()[2].strip()
        completion_name = enable.splitlines()[0].split(' for ', 1)[1].removesuffix(':')
        require(snippet in disable, 'disable does not name the same enable line')
        self.run(self.directory, 'bash', '--noprofile', '--norc', '-c',
                 snippet + '\ncomplete -p ' + shlex.quote(completion_name))
        # Disable is instruction-only: remove the startup line, start a fresh shell.
        self.run(self.directory, 'bash', '--noprofile', '--norc', '-c',
                 '! complete -p "$1" 2>/dev/null', 'disable-check', completion_name)
        require(files(Path(self.env['HOME'])) == before_setup, 'setup modified startup files')
        bin_dir = self.directory / ('installed-bin' if installed else 'checkout-bin')
        self.run(root, exe, 'setup', '--bin-dir', bin_dir)
        path_env = dict(self.env, PATH=str(bin_dir) + os.pathsep + self.env['PATH'])
        path_setup = self.run(self.directory, 'work', 'setup', '--completion', env=path_env)
        self.run(self.directory, 'bash', '--noprofile', '--norc', '-c',
                 path_setup.splitlines()[2].strip() + '\ncomplete -p work', env=path_env)

        nested = root / 'deep/nested'
        nested.mkdir(parents=True)
        require(self.readline(exe, nested, 'work start S-')[0]['replies'] == [story],
                'missing readline backlog suggestion')
        w('start', story)
        require(self.git(root, 'branch', '--show-current') == branch, 'plain start switched branch')
        require(self.readline(exe, nested, 'work review S-')[0]['replies'] == [story],
                'missing readline nested WIP')
        w('review', story)
        refreshed = self.readline(exe, nested, 'work review S-', 'work done S-')
        require(refreshed[0]['replies'] == [], 'stale readline WIP suggestion')
        require(refreshed[1]['replies'] == [story], 'missing readline review suggestion')
        w('start', story)  # ordinary return from review
        self.finish(exe, root, story)
        w('start', task)
        self.check_criterion(exe, root, task)
        before = files(root)
        require('Cannot accept a WIP ticket' in w('done', task, '--by', 'lab-reviewer',
                '--evidence', 'lab', ok=False), 'ordinary WIP acceptance was not refused')
        require('interactive terminal' in w('done', task, '--from-wip', '--by', 'lab-reviewer',
                '--evidence', 'lab', ok=False), 'non-TTY was not refused')
        self.preview(exe, root, 'done', task, '--from-wip',
                     '--by', 'lab-reviewer', '--evidence', 'lab')
        self.pty_accept(exe, root, task, 'no')
        self.pty_accept(exe, root, task, '')
        require('Cancelled.' in self.pty_accept(exe, root, task, None), 'EOF did not cancel')
        require(files(root) == before, 'refusal/decline/preview changed history or files')
        require(task not in self.completion(exe, nested, ['done', 'T-']), 'ordinary done suggests WIP')
        require(task in self.completion(exe, nested, ['done', '--from-wip', 'T-']), 'missing opt-in ID')
        self.pty_accept(exe, root, task, task)
        require(self.status(exe, root, task) == 'implemented', 'confirmation did not accept')
        require('\tv2\taccepted\twip\timplemented\t' in w('history', task), 'wrong direct event')

        # A nested board shadows its ancestor; explicit quoted roots override it.
        inner = root / 'deep/inner board'
        inner.mkdir()
        self.work(exe, inner, 'init')
        inner_epic = self.create(exe, inner, 'epic', 'Inner')
        inner_story = self.create(exe, inner, 'story', 'Inner story', inner_epic)
        self.work(exe, inner, 'start', inner_story)
        require(self.readline(exe, inner, 'work review S-')[0]['replies'] == [inner_story],
                'nearest readline board wrong')
        before = files(root)
        root_tokens = (shlex.quote(str(root)), '"' + str(root) + '"',
                       str(root).replace(' ', r'\ '))
        lines = [f'work --root{separator}{token} show S-'
                 for separator in (' ', '=') for token in root_tokens]
        for result in self.readline(exe, inner, *lines):
            require(result['replies'] == [story], f'explicit readline root wrong: {result}')
            require(result['line'] == result['input'][:-2] + story + ' ',
                    f'readline inserted wrong selected-board ID: {result}')
            if '--root=' in result['input']:
                require(result['words'][1:3] == ['--root', '='],
                        'equals-root regression did not exercise real Bash splitting')
        require(story in self.completion(exe, inner,
                ['--root', str(inner), '--root', str(root), 'show', 'S-']),
                'last explicit root did not win')
        self.run(inner, exe, '--root=' + str(root), 'show', story)
        # Shell-looking root tokens are data, not evaluated commands.
        unsafe_root = str(self.directory / '$(touch INJECTED)')
        require(not self.completion(exe, inner, ['--root', unsafe_root, 'show', '']),
                'invalid root unexpectedly returned IDs')
        invalid_lines = [
            f'work --root{separator}{shlex.quote(str(path))} review S-'
            for separator in (' ', '=')
            for path in (root / 'missing board', root / '.work/README.md', Path(unsafe_root))
        ]
        invalid_lines += ["work --root='' review S-", 'work --root "" review S-']
        for result in self.readline(exe, inner, *invalid_lines):
            require(not result['replies'] and result['line'] == result['input'],
                    f'invalid explicit root fell back or changed input: {result}')
        require(not (inner / 'INJECTED').exists(), 'completion executed path data')
        for command in (('show', story), ('history', story), ('list', '--all'), ('check',)):
            w(*command)
        w('assign', task, '--implementer', 'lab-author', '--reviewer', 'lab-reviewer', ok=False)
        require(files(root) == before, 'completion/read-only actions changed files/history')
        # The nested fixture is unrelated project data; commit it, do not delete it.
        self.finish(exe, root, epic)
        self.git(root, 'add', '.')
        self.preview(exe, root, 'commit', epic)
        w('commit', epic)
        histories = {identity: w('history', identity) for identity in (epic, story, task)}
        self.preview(exe, root, 'merge', epic)
        w('merge', epic)
        self.assert_cleanup(root, epic, (epic, story, task))
        clone = self.directory / ('installed base clone' if installed else 'checkout base clone')
        self.git(self.directory, 'clone', '--single-branch', '--branch', 'main',
                 '--no-local', str(root), str(clone))
        clone_exe = clone / '.workkit/work' if installed else exe
        require(not self.git(clone, 'branch', '-a').count('feature/'), 'feature ref leaked into clone')
        archived = {}
        for identity, history in histories.items():
            archived[identity] = self.work(clone_exe, clone, 'history', identity)
            require(archived[identity].startswith(history + '\n'), 'old event timestamps changed')
            require('\tv2\tarchived\tdone\t\t' in archived[identity], 'archive event missing')
            shown = self.work(clone_exe, clone, 'show', identity)
            require('\tv2\t' not in shown and '## Acceptance record' in shown,
                    'default show hides evidence or includes logs')
        self.preview(clone_exe, clone, 'reopen', story)
        self.work(clone_exe, clone, 'reopen', story)
        reopened = self.work(clone_exe, clone, 'history', story)
        require(reopened.startswith(archived[story] + '\n'), 'reopen changed saved timestamps')
        require(reopened.endswith('\tv2\treopened\tdone\tbacklog\t'), 'wrong reopen event')
        require(self.status(clone_exe, clone, epic) == 'wip', 'ancestor not reopened')
        require(self.status(clone_exe, clone, task) == 'done', 'sibling unexpectedly reopened')
        self.work(clone_exe, clone, 'check')
        for name, text in (('before-archive', histories[story]), ('archived', archived[story]),
                           ('reopened', reopened)):
            (self.directory / f'{name}.txt').write_text(text + '\n')
        sidecar, = clone.glob(f'.work/wip/{epic}-*/.history/.{story}.history')
        rows = [line.split('\t') for line in sidecar.read_text().splitlines()]
        require(all(len(row) == 6 and row[1] == 'v2' and
                    re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z', row[0])
                    for row in rows), 'invalid sidecar TSV')

    def assert_cleanup(self, root, container, identities):
        cleanup = self.git(root, 'log', 'main', '-1', '--format=%B')
        require(cleanup == f'chore: archive completed container [{container}]',
                'cleanup is not container-only one-line message')
        integration = self.git(root, 'log', 'main~1', '-1', '--format=%B')
        require('## Completed tickets' in integration and
                all(identity in integration for identity in identities),
                'integration lost the full completed-ticket list')

    def branches(self, installed):
        root, exe = self.repository('installed branches' if installed else 'checkout branches', installed)
        w = lambda *args, **kw: self.work(exe, root, *args, **kw)
        group = self.create(exe, root, 'group', 'Sibling setup')
        alpha = self.create(exe, root, 'epic', 'Alpha', group)
        beta = self.create(exe, root, 'epic', 'Beta', group)
        self.commit(root, f'Prepare siblings [{group}]')
        self.preview(exe, root, 'start', group, '--setup-branch')
        w('start', group, '--setup-branch')
        group_branch = self.git(root, 'branch', '--show-current')
        self.commit(root, f'Start group [{group}]')
        group_history = w('history', group)
        for identity, sibling, title in ((alpha, beta, 'alpha'), (beta, alpha, 'beta')):
            branch = f'feature/{identity}-{title}'
            sibling_status = self.status(exe, root, sibling)
            if identity == beta:
                # Existing branch with its own distinct commit: preserve its tip.
                self.git(root, 'switch', '-c', branch)
                (root / 'existing-marker').write_text('preserve this tip\n')
                self.commit(root, f'Existing beta tip [{beta}]')
                tip = self.git(root, 'rev-parse', 'HEAD')
                self.git(root, 'switch', group_branch)
                other = self.directory / 'occupied worktree'
                self.git(root, 'worktree', 'add', str(other), branch)
                before = files(root)
                error = w('start', identity, '--setup-branch', ok=False)
                require('already checked out' in error and files(root) == before,
                        'worktree conflict mutated board or did not explain conflict')
                # Manual recovery: release this clean disposable checkout, no force.
                self.git(root, 'worktree', 'remove', str(other))
            self.preview(exe, root, 'start', identity, '--setup-branch')
            w('start', identity, '--setup-branch')
            require(self.git(root, 'branch', '--show-current') == branch, 'wrong epic branch')
            if identity == beta:
                require(self.git(root, 'rev-parse', 'HEAD') == tip
                        and (root / 'existing-marker').exists(), 'existing branch reset')
            require(self.status(exe, root, sibling) == sibling_status
                    and w('history', group) == group_history, 'setup changed sibling/group')
            self.finish(exe, root, identity)
            self.git(root, 'add', '.')
            w('commit', identity)
            w('merge', identity)
            self.git(root, 'switch', group_branch)
        require(self.status(exe, root, group) == 'wip', 'epics implicitly accepted group')
        self.finish(exe, root, group)
        self.git(root, 'add', '.')
        w('commit', group)
        self.preview(exe, root, 'merge', group)
        w('merge', group)
        self.assert_cleanup(root, group, (group, alpha, beta))

    def guide(self):
        """Execute the maintained guide, not a second copied command list."""
        text = (SOURCE / 'docs/GIT.md').read_text()
        section = text.split('## Two sibling epics in separate worktrees\n', 1)[1]
        section = section.split('\n## Commit messages', 1)[0]
        blocks = re.findall(r'```sh\n(.*?)```', section, re.S)
        require(len(blocks) == 5, 'guide structure changed; inspect the executable examples')
        self.run(SOURCE, 'bash', '--noprofile', '--norc', '-eu', '-c',
                 '\n'.join(blocks))


def main():
    Path('/tmp/opencode').mkdir(exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='terminal-', dir='/tmp/opencode'))
    print(f'Artifacts: {directory}', flush=True)
    for installed in (False, True):
        label = 'installed' if installed else 'checkout'
        lab = Lab(directory / label)
        lab.run(lab.directory, 'python3', '--version')
        lab.run(lab.directory, 'bash', '--version')
        lab.run(lab.directory, 'git', '--version')
        lab.terminal(installed)
        lab.branches(installed)
        print(f'PASS: {label} completion, lifecycle, history/archive/reopen, branch setup/cleanup',
              flush=True)
    Lab(directory / 'guide').guide()
    print('PASS: maintained two-sibling worktree guide', flush=True)


if __name__ == '__main__':
    main()
