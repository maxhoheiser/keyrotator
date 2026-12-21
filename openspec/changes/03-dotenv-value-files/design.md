# Design

## Context

See proposal.md, Why. The state this change builds on:

- **01 on `main`** (01's design, Decisions 1 and 14). `keyrotator/files.py` holds the key tool's file functions,
  behaviour unchanged: `statements(text, *, tight=False)` (a quoted value that spans lines as one statement, by the
  number of its first line; `tight` reads `NAME = value` as `NAME=value`), `assignments(text)` (the `NAME=value` lines
  by name and the numbers of the lines it cannot read), `value(line)`, `filled` (`PLACEHOLDER`), `numbers`, `kinds`
  (`KIND_LINE`, `NAMED_LINE`), `names_of`, `shaped`, `write_variable`, `write_private`, `text_of`, `read_variable`,
  `filled_lines`, `read_held` and `apart`, with the regular expressions `ASSIGNMENT`, `OPENING`, `QUOTED`, `COMMENT`
  and `LOOSE`; the align step is in `keyrotator/steps.py`. Their tests are the key tool's, ported by module: 12 of
  `TestTheLinesOfAFile` and 1 of `TestALineWithASpaceBeforeTheEqualsSign` in `tests/unit/test_files.py`, 6 of
  `TestValidate` in `tests/unit/test_steps.py`, 17 of `TestAlign` in `tests/unit/test_align.py` (16 by 01's task 9.2,
  `test_drop_is_a_flag_of_align_alone` by its task 9.9), and the two that carry a value spanning lines through `check`
  (`tests/unit/test_steps.py::TestCheck::test_a_key_that_spans_lines_is_tried_and_recorded_whole`) and a whole file
  into its store
  (`tests/unit/test_update.py::TestAWholeFileIntoItsStore::test_a_value_that_spans_lines_goes_to_the_store_whole`): 38
  in all. Steps run through `steps.dispatch(config, words)`.
- **00 on `main`** (MAX-18 blocks MAX-7): the hooks run ruff and mypy from `uv.lock` in the project's environment with
  no `additional_dependencies`, `make lint` adds `ruff format --check .`, ruff selects 00's twenty families, mypy is
  strict, and CI's `Unit Tests` holds `keyrotator/` to a coverage floor of 90 % (00's design, Decisions 2, 5, 6, 7 and
  8).
- **01's spec.** 01's delta of `core/value-files` states the key tool's reading. This change renames "A value is
  read as a run reads it" (a run decodes escapes, this reading does not), modifies it and three more ("A value file is
  read by name and its other lines by number", "A quoted value may span lines", "One variable is written in place"),
  each with 01's scenarios kept, and adds five. The RENAMED name and the kept scenarios were re-copied from 01's text
  on disk on 2026-12-19 and are byte for byte 01's; task 1.1 compares them again with the text on `main` before any
  code (Decision 9). Archive needs 01's spec in `openspec/specs/` first.
- **Who reads the lines.** `assignments` (every step that reads a value file), `numbers` (validate's "not in the
  template" line numbers), `shaped` (align, with `tight=True`, over the file; its line index `first`; the statements
  of the template) and `write_variable` (a value that spans lines is replaced and kept whole). `kinds` and `names_of`
  read a template line by line. Templates are read with `Path.read_text()` in `steps.py` (validate, align, the lines
  of a place) and in the GitHub store, which hand the text to `names_of`, `kinds` and `shaped`.
- **Reading a file.** `Path.read_text()` opens the file with `newline=None`, universal newlines: CR LF and CR reach
  the caller as LF (https://docs.python.org/3/library/functions.html#open, `newline`;
  https://docs.python.org/3/library/pathlib.html#pathlib.Path.read_text). It keeps a leading U+FEFF: the default
  encoding is UTF-8, not UTF-8-SIG.
- **The library.** python-dotenv 1.2.4: `src/dotenv/parser.py` at the tag `v1.2.4`
  (https://github.com/theskumar/python-dotenv/blob/v1.2.4/src/dotenv/parser.py), byte for byte the file a scratch
  install of 1.2.4 holds, read on 2026-12-19. `parse_stream(stream: IO[str]) -> Iterator[Binding]` (L188);
  `Binding(key: str | None, value: str | None, original: Original, error: bool)`; `Original(string: str, line: int)`
  (L37-L46). `parse_binding` (L144) sets its mark, then reads `\s*` (L19) over any number of lines, so the blank lines
  above a statement and the leading blanks of its first line belong to its `original.string`, and `original.line` is
  the line its blanks start on. A quoted value (`'((?:\\.|[^'\\])*)'`, `"((?:\\.|[^"\\])*)"`, `re.DOTALL`, L27-L28)
  spans lines and skips any escaped character; after it come an optional comment (`[^\S\r\n]*#[^\r\n]*`, L30, blanks
  before `#` optional) and the end of the line (L31), or the binding is `error=True` and holds the rest of that line
  (`[^\r\n]*(?:\r|\n|\r\n)?`, L32: the alternation tries a lone CR first). `export ` is consumed, a name is
  `[^=\#\s]+` or single-quoted, blanks may stand before `=`, a name without `=` has `value=None`, a comment line has
  `key=None`. The `Reader` drops a leading U+FEFF (L73). `Binding.value` decodes ten escapes in double quotes
  (`\\`, `\'`, `\"`, `\a`, `\b`, `\f`, `\n`, `\r`, `\t`, `\v`; L33) and two in single quotes. `parse_stream` neither
  logs, nor interpolates, nor touches `os.environ` (that is `DotEnv` in `main.py`, not used). `dotenv.parser` is not
  in `dotenv.__all__`; it is a public module that python-dotenv's own `set_key` and `unset_key` use and its API
  reference documents. Its CHANGELOG (https://github.com/theskumar/python-dotenv/blob/v1.2.4/CHANGELOG.md) shows the
  grammar moving in patch releases: 1.2.3 strips the byte-order mark and stops an escaped backslash before a closing
  quote from swallowing the lines after it, 1.2.4 reads `KEY= # comment` as empty.

## Goals / Non-Goals

**Goals:**
- python-dotenv decides where a statement of a value file or a template ends; keyrotator decides which statement is
  an assignment and what it assigns (ARCHITECTURE D8, §9).
- Every ported file test passes unchanged; every input that reads differently is named, decided and pinned (OQ-1).
- No line of a file is lost: what python-dotenv would swallow into one error or one value is split where the key tool
  split it, and a write keeps every other line as the file holds it.

**Non-Goals:**
- No change to how a file is written: `write_variable` and `write_private` stay (mode 600, a temporary file replaced
  in one step); python-dotenv's `set_key` is not used (ARCHITECTURE §9: no fsync, no mode 600 for a new file).
- No escape decoding, no `${VAR}` interpolation, no `export` support: a value is what stands between its quotes.
- No new command or output line, and no module but `files.py` changes. `filled` and the align layout logic stay as
  01 ports them. `align` reads a file through `shaped`, so it reads a byte-order mark as validate does, but when it
  makes a missing file it writes the template's text as it stands (`steps.py`), a mark included: this change makes no
  promise about a mark in what `align` writes (Decision 6).

## Decisions

### 1. The lines of a text, from `parse_stream` (ARCHITECTURE D8, §9)

`files.py` reads every value file and template through one split and one splitter:

- `_rows(text) -> list[str]` (private): the text without a leading U+FEFF, split where `str.splitlines` splits it
  (Decision 6). The splitter, `names_of`, `kinds` and `shaped`'s index of a line by its number all start from it.
- `parsed(text, *, tight=False) -> Iterator[tuple[int, str, bool]]`: every line of the text once, in order, as
  `(number, raw, readable)`, a statement over several lines once, by the number of its first line.
- `statements(text, *, tight=False) -> Iterator[tuple[int, str]]`: `(number, raw)` for each item of `parsed`, the
  key tool's signature. Its ported test, which unpacks two values, and `write_variable` read it unchanged.

`parsed` runs `parse_stream(io.StringIO("\n".join(rows[start:]) + "\n"))` and places each `Binding` on the rows by
`original.line` and the line breaks in `original.string`. Its rules:

1. **Rows.** The rows are `_rows(text)`; python-dotenv sees them joined with LF, so its line count and the rows agree.
   A text with no rows yields nothing, and `parse_stream` is not called: the joined text would be one LF, which it
   reads as a blank line 1 the text does not hold, and `write_variable` on an existing empty file would write it.
2. **Blank rows.** The blank rows python-dotenv folds into the front of a binding are yielded each at its own number,
   as it stands (empty, or blanks alone), `readable` false. A last binding of blanks alone yields its rows so.
3. **Readable.** A statement is readable, an assignment, when its binding parsed (`error` false), has `=` (`value`
   not `None`), its text without outer blanks fully matches `ASSIGNMENT` (`[A-Za-z_][A-Za-z0-9_]*=…`), and, where it
   is more than one row, the key tool's condition for a value over lines holds, so that its closing quote is the first
   quote of its kind on any later row (the key tool's "first later line that holds that quote"):
   - its first row without outer blanks matches `OPENING`, a quote after `NAME=` that the row holds no second of
     (the key tool matched `rows[index].strip()`; Decision 3 row 4);
   - no row between its first and its last holds that quote, escaped or not (the note below Decision 3's table);
   - the first such quote on its last row is not escaped: the backslashes right before it, if any, are an even
     number (Decision 3 row 1). python-dotenv's closing quote is then that quote, and the binding already holds that
     only blanks or a comment follow it.

   Under `tight` a first row that matches `LOOSE` is read as `NAME=value` first, as the key tool does. Decision 2 says
   why the test is ours and not python-dotenv's.
4. **Split.** A statement over several rows that is not readable (an error, `export`, a loose first row outside
   `tight`, a name keyrotator does not read, a first row with a second quote of its kind, a quote of its kind on an
   inner row, an escaped first quote on its last row) yields its first row alone, unreadable, and parsing starts again
   at the next row. This is the key tool's rule that a line opening a quote it does not close "stands alone": it
   joined rows only after a first row that `OPENING` matched, up to the first later row holding that quote. It turns
   `A="first`, `B="2"` into line 1 unreadable and `B` read; `A="x\"`, `B=1`, `C="`… into line 1 unreadable and `B`,
   `C` read; and `A="x`, `b\"c`, `B=1`, `C="`, a line, `"` into lines 1 and 2 unreadable and `B`, `C` read, where
   python-dotenv alone swallows `B` into one error or into the value of `A` (it skips `\"` and closes at the quote of
   `C="`). No line is lost: every row is yielded once, and a write keeps it.
5. **Raw.** A statement's raw text is its rows as rule 1 gives them, joined with LF, without a final line break: the
   leading blanks of its first row kept, its inner rows untouched; under `tight`, a first row that matches `LOOSE` is
   written `NAME=value`. That is what the key tool's `statements` yields, so `write_variable`, which writes the raw
   texts joined with LF, keeps every other line byte for byte. A comment, a one-row error, `export`, a bare name: each
   is yielded at its number, `readable` false.

Who reads `readable`: `assignments` (the readable statements by name; every other one that is neither blank nor a
comment is unreadable), `numbers` (a readable statement of a name; Decision 3 row 6) and `shaped` (the file's copies
of a name). `write_variable` and `shaped`'s pass over the template read `statements`.

Kept: `ASSIGNMENT`, `LOOSE`, `COMMENT`, `QUOTED` (Decision 4 changes it) and `OPENING`, now the condition of rule 3
and no longer the start of a search. Deleted: the key tool's `statements` loop and its search for the row that closes
a quote (`closing = next(…)`). *Rejected:* keeping the key tool's parser (Decision 5; the owner chose to reuse
python-dotenv, Decision 3). *Rejected:* python-dotenv's boundaries without rule 4: an unclosed quote takes every line
up to the next quote into one error or one value, and `write_variable` then replaces those lines with one. *Rejected:*
`original.string` as the raw text: it holds the blank lines above a statement and its line break, so a write would
move or drop them.

### 2. Which statement is an assignment stays keyrotator's (ARCHITECTURE §4, the model unchanged in meaning)

python-dotenv accepts `export A=1`, `A = 1`, `'A'=1`, `A-B=1` and a bare `A`; the key tool names each unreadable, and
`test_a_value_file_is_read_by_name_and_its_other_lines_by_number` pins `export B=2` as unreadable line 4. Rule 3 keeps
that: the binding says whether the statement parsed and where it ends, `ASSIGNMENT` says whether it is a line
keyrotator reads. The spec states it in 01's requirement "A value file is read by name and its other lines by number",
modified, not in a second requirement beside it. `#NAME=` optional lines stay a template rule of `names_of`
(python-dotenv reads them as comments), `# secret` / `# variable` a rule of `kinds`, `change-me` and `<...>` a rule of
`filled`, and `NAME = value` a line told by number outside align and written `NAME=value` by it (01's requirements on
align, unchanged). *Rejected:* taking python-dotenv's `key` as the name: it changes what validate names, and a line a
person mistyped (`A = 1`) would be pushed where the key tool refuses it.

### 3. OQ-1, answered: python-dotenv's boundaries are adopted (ARCHITECTURE §12, a §13 entry)

ARCHITECTURE §12 says how OQ-1 is answered: "where it differs, the key tool's parser stays". The inputs below read
differently, and the owner decided on 2026-12-19 to adopt python-dotenv's statement boundaries anyway, as D8 asks
(reuse the library), with every difference named and pinned and no line lost. That departs from §12; task 3.1 writes
the row of ARCHITECTURE §13 and corrects §12 and §9.

The evidence, probes of 2026-12-19 over python-dotenv 1.2.4:

- **The ported tests.** The splitter of Decision 1, with `QUOTED` of Decision 4 and the byte-order mark of Decision
  6, put in place of the key tool's `statements`, `assignments`, `numbers`, `value`, `names_of` and `kinds`: all 242
  collected cases of the key tool's 174 tests pass, the 38 file tests of Context among them.
- **The consumers' templates.** Every template the five consumer repositories commit under `env.examples/` (33 files,
  1,114 lines, 360 names; none with CR LF, a byte-order mark, a value over lines or a line the key tool cannot read):
  the statements, the statements under `tight`, the assignments, `names_of`, `kinds`, every value and align's layout
  of each template against itself read the same as with the key tool. The root `.env.example` four of them track was
  not read, as no `.env*` file was (post-dualezustellung-sdk's AGENTS.md says its root file is the text of its
  `env.examples/env.example.test`). Their value files were not read; the follow-up compares them (tasks.md).
- **Shapes.** 56 texts read by both parsers side by side: CR LF, a form feed and U+2028 as line breaks, no final
  line break, trailing blank lines, an empty text, an indented comment and a line of blanks, `'A'=1`, `A\t=1`, a bare
  name, `export` over two lines, a loose line that opens a quote over three lines, a PEM block, a template with
  `#NAME=` and `# secret`, blank lines above a statement rule 4 splits, an escaped quote on an inner row in either
  kind of quote (with and without a value below it that python-dotenv would swallow), an escaped quote first on the
  last row, an escaped backslash before a closing quote, an opening line indented by blanks or a tab. The same
  statements, statements under `tight` and assignments for all but the shapes below, each also read on its own; a
  write of `A` into the six-line file of rule 4 keeps the same lines as the key tool's:

| Shape | Key tool | Now | Why accepted |
|---|---|---|---|
| 1. A backslash before the first quote of a later line: `A="x`, `y\"`, also `A="x`, `y\" # x"` | read over two lines, value `x`, a line break and `y\` (the escaped quote taken as the closing one) | lines 1 and 2 unreadable, the lines below read on their own, with or without a later quote | a run cannot read it so either (its quote is escaped: one error, or a value that runs on to a later quote); rule 3 keeps every line below it |
| 2. A closing quote followed by `#` without a blank: `y"#note`, `A="b"#note` | unreadable lines; on one line the value `"b"#note` | the value ends at the quote, the comment is dropped | a run reads `b`; the key tool pushed the quotes and the comment |
| 3. A quote closed before the value ends: `A='b'c`, `A="b" c`, `A="""x"""` | read, value with its quotes | unreadable, told by number | a run cannot read it either (python-dotenv warns and skips it); the line stays in the file |
| 4. A backslash before a quote of the opening line: `A="x\"`, `A='C:\dir\'`, `A="x\"y` | read; value `x\` (the escaped quote taken as the closing one), and for `A="x\"y`, which holds no other quote, the value `"x\"y` with its quotes | unreadable, told by number; it never spans lines | a run cannot read it either; the key tool's rule (rule 3) keeps every line below it: in `A="x\"`, `B=1`, `C="`… `B` stays a name and writing `A` keeps it |
| 5. A byte-order mark before the first name of a value file or a template | line 1 unreadable; a template loses its first name, or `kinds` refuses it | ignored by validate and `kinds`; writing a variable writes the file without it | an editor's mark is no part of a name (Decision 6) |
| 6. An unreadable line under a name the file reads on another line: `STRAY=…`, `STRAY="…` | told as not in the template and as unreadable | told as unreadable alone | `numbers` reads `readable`: one line, one reason |

CR LF is no row: a file read from disk reaches `files.py` with LF already (Context), and a text that still holds CR
LF reads as the key tool read it (Decision 6). An escaped quote on an inner row (`A="x`, `b\"c`, `y"`, and the
six-line file of rule 4) is no row either: rule 3 splits it where the key tool did, so its lines read the same,
where python-dotenv alone reads one value over the three lines or swallows the names below. The second row needs one
change outside the splitter (Decision 4).

For an escaped quote on a row after the first, the owner decided on 2026-12-19 that the key tool's reading wins:
a statement spans rows only where no row between its first and last holds a quote of its kind and the first one on
its last row is not escaped (rule 3), rule 4 splits the others, and no line is ever lost. python-dotenv's reading
would let a value run past names the key tool reads, and `write_variable` would then replace those lines with one.

### 4. `value()` stays keyrotator's: no escape decoding; its quotes end where the splitter's do

`value(line)` keeps reading the text between a value's quotes byte for byte (`QUOTED`) and an unquoted value without
a comment after blanks (`COMMENT`). `QUOTED` becomes
`(["'])((?s:(?:\\.|(?!\1)[^\\])*))\1(?:\s*#.*)?`: its quoted part skips an escaped character as python-dotenv's
expressions do (L27-L28), so `value()` ends a value at the quote the splitter ended it at, and its comment part takes
`#` with or without blanks before it (row 2). The key tool's lazy `(?s:.*?)` read `A="b\" # c"` as `b\`, and the
no-blank comment part alone would have read `A="b\"#c"` so too: a truncated value pushed, a digest that matches
nothing. Every ported `value()` case keeps its result under the new expression (probe of Decision 3), and
`A="b\"#c"` reads `b\"#c`, `A="b\" # c"` reads `b\" # c`. *Rejected:* `Binding.value`. It decodes the ten escapes of
Context in double quotes and `\'`, `\\` in single quotes, and reads `A= # note` as empty. That changes the digest of
any key with a backslash inside quotes, so the ledger stops knowing it and `check` sends it to `rotate --force`; it
also fails the ported case `value('A="') == '"'`. The cost: a run that reads such a value with python-dotenv gets it
decoded, and a store gets it as the file holds it. ARCHITECTURE §9 records it as a known difference beside OQ-6.

### 5. The stop rule

If a ported file test fails with the splitter and no rule of Decision 1 fixes it without changing what another ported
test asserts, the implementer stops at task 2.1, does not commit the splitter, and reports the input. The planner then
revises this change with the owner: either a rule that keeps the input, or the key tool's `statements()` stays,
python-dotenv is removed from the dependencies, and ARCHITECTURE §9 and OQ-1 say why. No partial adoption: one parser
decides every statement.

### 6. Line breaks and the byte-order mark: one split for every reader

`_rows` drops a leading U+FEFF and splits where `str.splitlines` splits: CR LF, CR and LF, and also a form feed,
U+2028 and the other breaks it knows, as the key tool's `text.splitlines()` did. The splitter, `names_of`, `kinds`
and `shaped` (its `first` index and its passes) read `_rows`, so every reader numbers a line alike.

- **CR LF.** A text that reaches `parse_stream` with CR LF breaks the splitter twice. An error binding ends after the
  CR (L32 tries a lone CR first), the next binding's `\s*` takes the LF and counts it again: a blank line that is not
  in the file, every later number one too high, and `write_variable` adds that line. A value over lines keeps CR LF
  inside it, so its bytes and its digest change. Joined with LF, python-dotenv counts only LF, and since `_rows` has
  taken out every break `splitlines` knows, its count and the rows agree. A file read from disk has LF already
  (Context); the rule covers a text handed to the functions as it is.
- **Byte-order mark.** python-dotenv drops it (L73), but the rows would keep it on line 1. `_rows` drops it, and
  because `names_of`, `kinds` and `shaped` call `_rows` on the text they are given, a template read in `steps.py` or
  the GitHub store is covered with no change there. What the spec promises and the tests pin is validate, `kinds` and
  `write_variable`, which writes the rows without the mark. `align` making a missing file writes the template's text
  as `steps.py` reads it (01's `write_private(file, template.read_text())`), so a template's mark is copied; that
  stays, as no module but `files.py` changes (Non-Goals).

*Rejected:* dropping the mark where a file is read (`text_of`, the template readers in `steps.py` and the GitHub
store): three modules change and a text handed in keeps it. *Rejected:* replacing only CR LF and CR before
`parse_stream` and indexing `shaped` by `split("\n")`: a form feed or U+2028 would then end a line for the key tool's
ported numbering and not for the new one.

### 7. OQ-6 and `gh variable set`: documented limits (ARCHITECTURE §12; VENDOR-FACTS §7)

A PEM value read from a file keeps its final line break (the spec's PEM requirement). `gh secret set` reads stdin and
trims trailing `\r\n` (VENDOR-FACTS §7, `secret/set/set.go#L413-L433`), so the GitHub secret holds the value without
it. GitHub gives no secret back, and `verify` proves a secret by its date (01), so nothing in keyrotator compares the
two. Whether a consumer needs the final line break is answered in post-dualezustellung-sdk's adoption change;
ARCHITECTURE §12 records the limit, and `docs/ADOPTING.md` (12) repeats it. No code.

`gh variable set` does the same, read on 2026-12-19 at the commit VENDOR-FACTS §7 pins: `getBody` reads all of stdin
and returns `bytes.TrimRight(body, "\r\n")`
(https://github.com/cli/cli/blob/e76c5f02e39f3936b0ac215b4f6594fea3b7ab6f/pkg/cmd/variable/set/set.go#L265-L285, the
trim at L284). A variable whose value ends in a line break is stored without it; `verify` reads a variable's value
back (`gh variable list --json name,value`) and would show "another value" for good. No consumer table holds such a
variable (a certificate is a secret). Task 3.1 adds the fact to VENDOR-FACTS §7 and records the limit beside OQ-6.
*Rejected:* comparing a variable without its final line break in `verify`: it would call two values the same where
one ends in a line break on purpose, and it changes 01's step for a table no consumer has.

### 8. The pin: `python-dotenv>=1.2.4,<1.3`

1.2.4 is the version the probes read: its quoted-value expressions skip any escaped character, its `Reader` drops a
byte-order mark, and 1.2.3 and 1.2.4 changed the grammar (Context), so no earlier release reads the same. A
consumer's `uvx --from git+…@vX.Y.Z` resolves the range afresh, with no lock, so a later release could move a
statement boundary under a released keyrotator; the cap keeps that to 1.2.x patches, and the contract test of task 1.2
and the ported tests run on every bump of keyrotator's own lock (Dependabot, weekly, a release 14 days old at the
earliest, `.github/dependabot.yml`). *Rejected:* `>=1.0`, the consumers' own floor: older releases keep the
byte-order mark and read escapes otherwise. *Rejected:* `==1.2.4`: every patch release would block the consumers' own
bumps.

The cost for a consumer: ARCHITECTURE §10 puts keyrotator into a Python repository's dev group, so the cap holds that
repository's own python-dotenv below 1.3 until keyrotator widens it. A bump flows in three steps: a pull request in
keyrotator (Dependabot's or a person's) raises the cap, and its file tests and the contract test decide; it is titled
`Fix:` so CD cuts a release (a `Chore:` cuts none); the consumer then moves its keyrotator tag and its python-dotenv in
one pull request, since Dependabot does not follow git tags (§10).

`[tool.mypy]` ignores no missing import, so mypy needs the package once `files.py` imports `dotenv.parser`. Since 00
the mypy hook runs `uv run --frozen mypy` in the project's environment and no hook declares `additional_dependencies`
(00's design, Decision 6), so the dependency of task 1.2 reaches the hook as it reaches `make lint`, at the version
`uv.lock` holds; task 2.1, the first task that imports it, proves it with `uv run pre-commit run mypy --all-files`.

### 9. The blocks copied from 01 are copied again at apply time

01 is still being revised while this change is planned, so a RENAMED name or a scenario this delta keeps from 01 can
drift from 01's text. The owner's rule: every RENAMED and MODIFIED block copied from 01 is copied again when this
change is applied. Task 1.1, the first task, compares them with 01's requirements as `main` holds them
(`openspec/specs/core/value-files/spec.md` once 01 is archived, else 01's change folder): the FROM name is 01's
name, and each scenario of 01 that a MODIFIED requirement keeps is 01's text byte for byte. Where a block differs,
or 01's requirement text changed what this change's modified text builds on, task 1.1 stops before any code: the
planner copies the blocks over and a new review round records the plan, because `make specs`
(`scripts/validate_specs.py`) fails on a plan that changed after its `review.md` was written. The blocks were
re-copied from 01's text on disk on 2026-12-19 and equal it. *Rejected:* trusting the copy made at planning time:
archive would then merge a stale scenario over 01's. *Rejected:* the implementer copying the blocks: the edit voids
the review record, and the gate stops the next push anyway.

## Risks / Trade-offs

- [python-dotenv changes its grammar in a patch release, as 1.2.3 and 1.2.4 did] → the floor and cap of Decision 8,
  the contract test of task 1.2 and the ported tests on every bump of the lock. A consumer's `uvx` can still meet a
  1.2.x patch keyrotator has not run; accepted, as the contract test fails on the bump of the lock that brings it.
- [A consumer's real file holds one of the shapes of Decision 3] → validate names a line that is now unreadable, or
  reads one it named before; the adoption change of each consumer runs validate with keyrotator beside the key tool
  on the owner's files (Workflow follow-up). A key held in row 1, 2 or 4 gets a new digest or none: `check` says the
  ledger does not know it, or that the file holds no such line, as for any key a person wrote.
- [The splitter parses again after a statement it splits] → only from the next row on, so a file is read at most
  once per such statement; value files are short.
- [A run decodes escapes that keyrotator keeps] → Decision 4; recorded in ARCHITECTURE §9.

## Migration Plan

Nothing to migrate: no file format, ledger or command changes. A digest changes only for a key held in row 1 or
row 4 (now unreadable) or row 2 (its value without the quotes and the comment) of Decision 3; `check` reports it and
`rotate <key> --force` makes one the ledger knows. Rollback is reverting the commits of tasks 2.1 to 2.3 and the
dependency of 1.2.

## Open Questions

- OQ-1: answered by Decision 3, the owner's decision with its evidence; task 3.1 closes it in ARCHITECTURE §12 and
  writes the §13 row.
- OQ-6: a documented limit (Decision 7); its answer for a consumer is that consumer's adoption change.
- Whether `gh variable set` trims a trailing line break: answered from gh's source (Decision 7); task 3.1 records it.
