# Contributing

Keep the default workflow useful for a solo maintainer using an editor and Git.
Discuss format/lifecycle changes through an epic before adding machinery. Prefer
small behavior increments and standard-library Python. Document compatibility
changes and preserve unknown metadata fields and existing project instructions.

Add regression tests for meaningful file mutations, validation, installation, and
lifecycle behavior. Run the test suite and dogfood board validation. Do not commit
cache files, local lock directories, generated archives, or secrets.

Development requires Python 3.10+ and Git on a Unix-like system; the toolkit and
unit tests use only the Python standard library. From a full-history checkout:

```sh
python3 -m unittest discover -s tests -v
./work --root . check
```

Use a full clone rather than a history-free source archive to validate the
development board's archived dependencies. Release automation and explicit
publication gates are documented in [publishing](docs/PUBLISHING.md).

Use `./work --help` for commands. Read only relevant references from the
CONVENTION.md index. Keep historical changes in CHANGELOG.md, not ordinary
skill context. Describe the supported first-release contract rather than
requiring users to follow prototype migration steps.

For completion, state writes, or archive preservation, start with the
[runtime code map and module-layout decision](docs/MODULE_LAYOUT.md).
The [terminal workflow lab](docs/TERMINAL_WALKTHROUGH.md) exercises checkout and
installed launchers, real TTY acceptance, sidecar archive/reopen, branch setup,
and the maintained parallel-worktree examples on disposable repositories.

Use the .work board for substantial changes. Commit messages retain the item ID.
Bug reports and public contributions may also use GitHub issues/PRs; maintainers
can translate accepted work into local tickets without requiring every visitor
to learn the system first.
