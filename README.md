# keyrotator

A command-line tool and Python library that keeps the keys of a repository in step: the value files a checkout
holds (`.env.test`, `.env.github.<store>`), the GitHub stores they feed (environments and repository variables), and
a ledger that records when each key arrived and when it is due. It checks a key, pushes it, verifies the stores,
prunes the key it replaced, and makes the keys a provider lets it make. It never prints, logs or puts a key on a
command line.

keyrotator replaces the `scripts/key_tool.py` that five repositories copy today.

> Status: planned. The board is the Linear project [keyrotator](https://linear.app/maxhoh/project/keyrotator-f499c545a1b1);
> nothing is released yet.

## Install

Releases are GitHub tags and releases only; the name `keyrotator` on PyPI belongs to an unrelated project, so this
package is never published there. Run a tagged release with uv:

```bash
uvx --from git+https://github.com/maxhoheiser/keyrotator@v0.1.0 keyrotator
```

or pin it in a project:

```toml
[tool.uv.sources]
keyrotator = { git = "https://github.com/maxhoheiser/keyrotator", tag = "v0.1.0" }
```

## Releases

CD tags `vX.Y.Z` on `main` from the titles of the merged pull requests and attaches the wheel and the sdist to the
GitHub release: `Feature:` bumps the minor version, `Fix:`, `Perf:` and `Security:` the patch version, and
`Refactor:`, `Test:`, `Docs:`, `CI:` and `Chore:` release nothing. A title with `!` after `Feature`, `Fix`, `Perf`
or `Security` bumps the major version, see [CHANGELOG.md](CHANGELOG.md), which lists every breaking change with its
replacement.

## Develop

```bash
make prepare    # venv, dependencies, editable install, pre-commit hooks, git-secrets patterns
make lint       # ruff check, ruff format --check, mypy
uv run pytest tests/unit -q
make specs      # OpenSpec validation, strict
```

How work is planned, implemented and reviewed: [AGENTS.md](AGENTS.md) and [docs/WORKFLOW.md](docs/WORKFLOW.md).

## License

[MIT](LICENSE)
