"""Exercise generated completion through real Bash readline, never execute input."""
import os
from pathlib import Path
import pty
import re
import select
import shlex
import subprocess
import tempfile
import time


def root_spellings(path):
    """Keep : and = unquoted in one spelling, even beside escaped whitespace."""
    text = str(path)
    return [
        re.sub(r'([^a-zA-Z0-9_./:=é-])', r'\\\1', text),
        shlex.quote(text),
        '"' + re.sub(r'([\\\"$`])', r'\\\1', text) + '"',
        shlex.quote(text[:len(text) // 2]) + '""' + shlex.quote(text[len(text) // 2:]),
    ]


def readline_completions(exe, cwd, lines, env=None):
    """Send Tab, capture context/replies, then clear input; tuples set the cursor."""
    Path('/tmp/opencode').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='work-readline-', dir='/tmp/opencode') as tmp:
        root = Path(tmp)
        script = subprocess.run([str(exe), 'completion', 'work'], cwd=cwd, env=env,
                                capture_output=True, text=True, check=True).stdout
        (root / 'completion.bash').write_text(script)
        capture = root / 'capture'
        tokens = root / 'tokens'
        replies = root / 'replies'
        binding = (f'printf "%s" "$READLINE_LINE" > {shlex.quote(str(capture))}; '
                   'READLINE_LINE=; READLINE_POINT=0; '
                   'printf "\\n__WORK_CAPTURED__\\n"')
        binding_key = shlex.quote(r'"\C-x\C-e":' + binding)
        rc = root / 'bashrc'
        rc.write_text(f'''source {shlex.quote(str(root / 'completion.bash'))}
PS1='__WORK_READY__> '
PS2='__WORK_CONTINUED__> '
bind 'set editing-mode emacs'
bind 'set enable-bracketed-paste off'
bind '"\\C-i": complete'
bind -x {binding_key}
_capture_work() {{
    printf '%s\\0' "$COMP_CWORD" "$COMP_WORDBREAKS" "$COMP_LINE" "$COMP_POINT" "${{COMP_WORDS[@]}}" > {shlex.quote(str(tokens))}
    _work_complete
    printf '%s\\0' "${{COMPREPLY[@]}}" > {shlex.quote(str(replies))}
}}
complete -F _capture_work work
''')
        environment = dict(env or os.environ, HOME=str(root), INPUTRC='/dev/null', TERM='dumb')
        for key in ('BASH_ENV', 'ENV', 'PROMPT_COMMAND', 'SHELLOPTS', 'BASHOPTS'):
            environment.pop(key, None)
        master, slave = pty.openpty()
        process = None
        transcript = bytearray()

        def wait_for(marker):
            start = len(transcript)
            deadline = time.monotonic() + 30
            while marker not in transcript[start:]:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not select.select([master], [], [], remaining)[0]:
                    raise AssertionError(f'Bash readline timeout: {transcript!r}')
                try:
                    chunk = os.read(master, 65536)
                except OSError as error:
                    raise AssertionError(f'Bash exited: {transcript!r}') from error
                if not chunk:
                    raise AssertionError(f'Bash exited: {transcript!r}')
                transcript.extend(chunk)

        try:
            process = subprocess.Popen(['bash', '--noprofile', '--rcfile', str(rc), '-i'],
                                       cwd=cwd, env=environment,
                                       stdin=slave, stdout=slave, stderr=slave)
            os.close(slave)
            slave = None
            wait_for(b'__WORK_READY__> ')
            results = []
            for request in lines:
                line, point = (request, len(request)) if isinstance(request, str) else request
                if any(char in line for char in '\n\r\t'):
                    raise ValueError('Only a single unfinished command line is supported')
                # No Enter: neither the command line nor shell-looking path data runs.
                os.write(master, (line + '\x02' * (len(line) - point) + '\t\x18\x05').encode())
                wait_for(b'__WORK_CAPTURED__')
                fields = tokens.read_bytes().decode().rstrip('\0').split('\0')
                results.append(dict(input=line, line=capture.read_text(),
                                    cword=int(fields[0]), wordbreaks=fields[1],
                                    comp_line=fields[2], point=int(fields[3]),
                                    words=fields[4:],
                                    replies=[s for s in replies.read_text().split('\0') if s]))
            return results
        finally:
            if slave is not None:
                os.close(slave)
            if process is not None:
                if process.poll() is None:
                    process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            os.close(master)
