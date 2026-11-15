"""Keep the documented disposable walkthrough runnable in the ordinary suite."""
from pathlib import Path
import tempfile
import unittest

from verify_terminal import Lab


class TerminalWalkthroughTests(unittest.TestCase):
    def lab(self):
        Path('/tmp/opencode').mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(prefix='terminal-test-', dir='/tmp/opencode')
        self.addCleanup(temp.cleanup)
        return Lab(Path(temp.name) / 'lab')

    def test_checkout_terminal_and_branch_walkthrough(self):
        lab = self.lab()
        lab.terminal(False)
        lab.branches(False)

    def test_installed_terminal_and_branch_walkthrough(self):
        lab = self.lab()
        lab.terminal(True)
        lab.branches(True)

    def test_maintained_two_sibling_worktree_guide(self):
        self.lab().guide()
