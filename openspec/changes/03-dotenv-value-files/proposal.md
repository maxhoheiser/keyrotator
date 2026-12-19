# Proposal

## Why

The key tool reads value files with a statement parser of its own: `statements()` and the regular expression
`OPENING` decide where a statement ends, whether a quote that opens a value closes on a later line (a PEM pair), and
which line number a broken line is told by. ARCHITECTURE D8 and §9 move that work to python-dotenv's `parse_stream`,
the parser the consumers' own test suites read the same files with (leikom-sdk, post-dualezustellung-sdk and
hausmeister depend on python-dotenv), and OQ-1 asks whether it reads every value file the way the key tool does. 36
of the key tool's 174 tests (the classes `TestTheLinesOfAFile`, `TestALineWithASpaceBeforeTheEqualsSign`,
`TestValidate`, `TestAlign`) and two more that carry a value spanning lines through `check` and `push` pin that
reading; post-dualezustellung-sdk keeps a client certificate and its key as multi-line PEM values, so a parser that
splits one breaks its `check` and `push`.

Board step **03** (`03-dotenv-value-files`, Linear **MAX-7** "03 · Value files on python-dotenv", milestone **M0
Core**). It depends on **01** (`01-core-port`, MAX-5), which ports the key tool's parser and its tests into
`keyrotator/files.py`; it blocks **12** (`12-release-0-1-0`, MAX-16).

## What Changes

- `keyrotator/files.py` splits a value file or a template into statements with python-dotenv's
  `dotenv.parser.parse_stream`, through `parsed(text, tight)`, which yields each statement once as `(number, raw,
  readable)`; `statements()` stays its `(number, raw)` view with the key tool's signature. The raw text is the
  statement's lines as the file holds them, its blank lines and leading blanks kept. The key tool's statement loop
  and its search for the line that closes a quote are deleted; `OPENING` and that search's rule (the first later line
  that holds the quote closes the value) stay as the condition under which a statement python-dotenv reads over
  several lines is one value.
- The rules python-dotenv does not have stay keyrotator's: a statement is an assignment only where it is `NAME=value`
  with `NAME` matching `[A-Za-z_][A-Za-z0-9_]*` and `=` right after it, so `export NAME=`, `NAME = value` outside
  `align`, a quoted or dotted name and a bare name stay unreadable; `value()` reads a value byte for byte between its
  quotes and decodes no escape; `#NAME=` optional template lines, `# secret` / `# variable` kinds, placeholder
  detection (`change-me`, `<...>`), `align`'s layout and `write_variable` (mode 600, atomic) stay as 01 ports them.
  python-dotenv's `set_key` is not used (ARCHITECTURE §9).
- No line is lost: a statement over several lines that is no assignment is split after its first line, which is
  unreadable, and reading goes on with the next line. That covers an error and every value the key tool would not let
  span lines: a quote on the opening line with a second quote of its kind, and an escaped quote of its kind on a
  later line, which python-dotenv skips and the key tool took as the closing one (the owner's decision of
  2026-12-19: the key tool's "first later line that holds that quote"). python-dotenv alone would read `A="x`,
  `b\"c`, `B=1`, `C="`… as one value up to the quote of `C="`; here lines 1 and 2 are unreadable and `B` and `C` are
  read, as before.
- One split for every reader: a byte-order mark is dropped and the lines are split as the key tool split them (CR LF,
  CR and LF alike) in the splitter, `names_of`, `kinds` and `shaped`, so templates are covered and no other module
  changes.
- `value()`'s quoted part ends where the splitter ends a value: at the first quote no backslash escapes, a comment
  right after it dropped.
- OQ-1 is answered by the owner's decision of 2026-12-19, with evidence (design.md, Decision 3): python-dotenv's
  statement boundaries are adopted although ARCHITECTURE §12 said the key tool's parser stays where they differ; an
  ARCHITECTURE §13 row records the departure. With the splitter in place, all 242 cases of the key tool's 174 tests
  pass, and the 33 templates the five consumers commit read the same. Five shapes and one way of telling read
  differently, each pinned by a test: a backslash before the first quote of a later line (`A="x`, `y\"`) closes no
  value, so both lines are unreadable; a closing quote followed directly by `#` closes it; a quote closed before the
  value ends (`A='b'c`) is unreadable; a backslash before a quote of the opening line (`A="x\"`, `A="x\"y`) is
  unreadable and never spans lines; a byte-order mark before the first name is ignored by validate, `kinds` and a
  write; an unreadable line is told only as unreadable.
- `python-dotenv>=1.2.4,<1.3` becomes a runtime dependency beside keyring, locked in `uv.lock`.
- OQ-6 is documented, not coded: `gh secret set` drops the final line break of a PEM value (VENDOR-FACTS §7), and
  `gh variable set` does the same (read from gh's source, added to VENDOR-FACTS §7); ARCHITECTURE §12 records both
  limits for the adoption changes.
- Not **BREAKING**: no command, flag, output line or file format changes; the shapes are lines no ported test or
  committed template holds and that python-dotenv, which the consumers' runs read with, does not read as the key tool
  did either.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `core/value-files`: which lines are assignments and that a line is told once; a value read without its quotes and
  comment, escapes kept (renamed from "A value is read as a run reads it"); how a quoted value that spans lines ends
  (at the first quote of its kind on a later line) and when it may not span; writing a variable keeps every other
  line as the file holds it; the line number after blank lines; a quote closed before its value ends; a byte-order
  mark in a value file or a template, for validate, `kinds` and a write; CR LF; a PEM pair read byte for byte. The
  RENAMED name and the scenarios kept from 01 are 01's text, copied again before any code (design.md Decision 9).

## Impact

- Code: `keyrotator/files.py` (`_rows`, `parsed`, `statements`, `assignments`, `numbers`, `names_of`, `kinds`,
  `shaped`'s reading, `QUOTED`); `write_variable` and every caller keep their signatures. No other module changes.
- Configuration: `.pre-commit-config.yaml`, where the mypy hook's `additional_dependencies` gain
  `python-dotenv==<the version uv.lock holds>` beside keyring: the hook's own environment has neither, and its `args`
  leave out `--ignore-missing-imports` (design.md Decision 8).
- Dependencies: `pyproject.toml` `dependencies` gains `python-dotenv>=1.2.4,<1.3`; `uv.lock` is regenerated. The core
  still runs under `uvx` in a repository with no Python (ARCHITECTURE §3). A Python consumer's own python-dotenv stays
  below 1.3 until keyrotator widens the range (design.md, Decision 8).
- Tests: the ported file tests unchanged; new tests for the shapes, for an escaped quote on an inner line, for line
  numbers below blank lines, for the lines that stay unreadable, for an indented opening line, for CR LF and the
  byte-order mark in files and templates, for lines a write keeps (an empty file included), for a PEM-shaped pair,
  and for the `Binding` fields the package reads.
- External systems: none. The change reads only the file system of a checkout, through files the tests generate in
  `tmp_path`; no network, store, provider or keychain.
- Docs: ARCHITECTURE §9 (the parser row), §12 (OQ-1 answered, OQ-6 documented), §13 (the departure from §12),
  VENDOR-FACTS §7 (`gh variable set` trims a trailing line break), AGENTS.md Code Structure, CHANGELOG
  `## Unreleased`.
- Open questions: OQ-1, answered here (design.md, Decision 3); OQ-6, a documented limit (design.md, Decision 7).
- Linear: MAX-7. The pull request opens with `Closes MAX-7`.
