# Tasks

Every task needs 01 on `main`: `keyrotator/files.py` with the key tool's file functions, `steps.dispatch(config,
words)` and their ported tests (design.md, Context); a test of a step runs it through `main(config, …)`. New tests go
into `tests/unit/test_files_dotenv.py`, each with the marker `unit`, generating every value they need
(`secrets.token_urlsafe`, random bytes for PEM-shaped text) under `tmp_path`; a test of a function of `files.py` calls
it on a text it builds. One pull request, which opens with `Closes MAX-7`. 00 is on `main` too (design.md Context): a
finding of its ruff families is fixed, or answered by a per-file ignore or a `# noqa: <code>` with its reason in the
comment line above, and CI's `Unit Tests` holds `keyrotator/` to its coverage floor of 90 %.

## 1. Before the code

- [ ] 1.1 Copy 01's blocks again (design.md Decision 9). Compare the RENAMED and MODIFIED blocks of
      `openspec/changes/03-dotenv-value-files/specs/core/value-files/spec.md` with 01's requirements as `main` holds
      them: `openspec/specs/core/value-files/spec.md` once 01 is archived, else
      `openspec/changes/01-core-port/specs/core/value-files/spec.md`. The FROM name is 01's requirement name, and every
      scenario of 01 that a MODIFIED requirement keeps ("Names, a repeated name and lines that are not assignments",
      "Quotes and comments", "A PEM block", "A quote no line closes", "A line beside a value that spans lines", "Mode
      and link") is 01's text byte for byte. Where anything differs, or 01's requirement text changed what this
      change's modified text builds on, stop before any code and report the blocks: the planner copies them over
      (`/openspec-update-change 03-dotenv-value-files`) and a new review round records the plan in `review.md`, since
      `make specs` fails on a plan that changed after its review. Then go on with 1.2.

      Verify: every kept scenario and the FROM name equal 01's text on `main` (compare the blocks); `make specs`
      passes. No commit: the copy, where one is needed, is the planner's commit.
- [ ] 1.2 Add `python-dotenv>=1.2.4,<1.3` to `[project] dependencies` in `pyproject.toml` and run `uv lock`
      (design.md Decision 8). Add `test_parse_stream_gives_what_the_splitter_reads` to
      `tests/unit/test_files_dotenv.py`: for a text of a comment line, two blank lines, `A=1`, a double-quoted value
      over two lines and the line `B='x'y`, the bindings of `dotenv.parser.parse_stream` carry `key`, `value`,
      `original.string`, `original.line` and `error` as design.md Context states (the two blank lines lead the
      `original.string` of `A=1` and its `original.line` is the first of them; the quoted value is one binding; `B='x'y`
      has `error` true), and a text that starts with `U+FEFF` gives no `original.string` holding it.

      Verify: `uv run pytest tests/unit/test_files_dotenv.py -q` passes; `uv lock --check` passes; `make lint` passes.
      Commit `Chore: add python-dotenv to read value files`.

## 2. Statements from python-dotenv

- [ ] 2.1 In `keyrotator/files.py`, add `_rows(text)` and `parsed(text, *, tight=False)` as design.md Decision 1
      states (rules 1 to 5), make `statements` the `(number, raw)` view of `parsed`, rewrite `assignments` and
      `numbers` on `readable`, make `shaped` read `readable` and index its lines by `_rows(text)`, and delete the key
      tool's `statements` loop with its search for the row that closes a quote. `OPENING` stays, as the first
      condition of rule 3 on the first row without its outer blanks. `write_variable` keeps reading `statements`; no
      signature changes. `.pre-commit-config.yaml` stays as it is (design.md Decision 8). Tests first, in
      `tests/unit/test_files_dotenv.py`:
      - `test_an_unreadable_line_below_blank_lines_is_told_by_its_own_number`,
        `test_a_name_no_template_lists_below_a_comment_is_told_by_its_own_number`,
        `test_a_line_split_from_a_statement_below_blank_lines_is_told_by_its_own_number` (line 4 unreadable, line 5
        not in the template);
      - `test_five_lines_python_dotenv_reads_are_unreadable_here`, `test_a_line_that_cannot_be_read_is_told_once`
        (validate's "not in the template" line names line 1 alone);
      - `test_an_escaped_quote_on_an_inner_line_leaves_the_three_lines_apart` (`A="x`, `b\"c`, `y"`, `B=1`: lines 1
        to 3 unreadable, `B` read),
        `test_an_escaped_quote_on_an_inner_line_does_not_swallow_the_names_below` (validate on the six lines `A="x`,
        `b\"c`, `B=1`, `C="`, a generated line, `"` against a template of `A`, `B`, `C`: lines 1 and 2 unreadable,
        `A` alone missing, the generated line not in the output),
        `test_writing_beside_an_escaped_quote_on_an_inner_line_keeps_every_line` (`A` written into those six lines:
        the file holds the same six lines but line 1),
        `test_a_backslash_before_the_first_quote_of_a_later_line_closes_no_value` (`A="x`, `y\"`, `B=1` with and
        without `C="`, a generated line and `"` after it, and `A="x`, `y\" # x"`, `B=1`: lines 1 and 2 unreadable
        each time, `B` read, `C` one value where it is there);
      - `test_text_after_a_closing_quote_is_unreadable_and_never_printed`,
        `test_text_after_a_closing_quote_on_a_later_line_leaves_the_next_lines_readable`;
      - `test_a_backslash_before_the_quote_on_one_line_is_unreadable` (`A="x\"`, `A='C:\dir\'` and `A="x\"y`, each
        alone in a file),
        `test_a_backslash_before_the_quote_keeps_the_lines_below_readable` (`B` read, `C` one value over its lines),
        `test_writing_beside_a_line_a_backslash_keeps_from_spanning_keeps_every_line` (`B=1` and every line of `C`
        still in the file after `A` is written);
      - `test_an_indented_opening_line_opens_a_value_over_lines` (`  PEM="first`, `second`, `third"` and `B=1`:
        `PEM` one value over three lines, no line unreadable, and a write of `B` keeps the indented line as it was);
      - `test_an_indented_comment_and_a_line_of_blanks_survive_a_write` (the file's bytes equal the old ones with
        `B`'s line alone replaced);
      - `test_a_cr_lf_text_reads_as_lf_with_its_own_line_numbers` (`assignments` and `numbers` on the text itself,
        no CR in any raw text of `statements`, and validate on the file written with CR LF bytes),
        `test_writing_into_a_cr_lf_file_adds_no_line_and_ends_each_in_lf` (and a write into an existing empty file
        leaves the one line `B=` with its value, no blank line before it; `statements("")` yields nothing);
      - `test_a_byte_order_mark_is_no_part_of_the_first_name`,
        `test_a_variable_written_into_a_file_with_a_byte_order_mark_drops_it` (mode 600 asserted);
      - `test_a_generated_pem_pair_is_read_and_kept_byte_for_byte`.

      Each test of a step asserts its captured output holds none of the values it generated (TESTING §2). If a
      ported test fails and no rule of Decision 1 fixes it without changing another ported assertion, stop without
      committing and report the input (design.md Decision 5).

      Verify: `uv run pytest tests/unit -q` passes, the 38 ported parser tests included; `git diff main --
      tests/unit/test_files.py tests/unit/test_align.py tests/unit/test_steps.py tests/unit/test_update.py
      tests/unit/test_commands.py` prints nothing; `grep -n "closing = next" keyrotator/files.py` prints nothing;
      `uv run pre-commit run mypy --all-files` passes with `.pre-commit-config.yaml` unchanged. Commit
      `Feature: read value file statements with python-dotenv`.
- [ ] 2.2 Make `names_of` and `kinds` read their template through `_rows` (design.md Decision 6), so a template that
      starts with a byte-order mark keeps its first name and its first kind; no other module changes. Tests first:
      `test_a_template_saved_with_a_byte_order_mark_lists_its_first_name` (validate against it) and
      `test_a_github_template_saved_with_a_byte_order_mark_keeps_its_first_kind` (`kinds` gives `A` as a secret and
      raises nothing).

      Verify: `uv run pytest tests/unit -q` passes; `git diff main -- keyrotator/steps.py keyrotator/stores` prints
      nothing. Commit `Feature: ignore a byte-order mark at the start of a template`.
- [ ] 2.3 Change `QUOTED` to `(["'])((?s:(?:\\.|(?!\1)[^\\])*))\1(?:\s*#.*)?` (design.md Decision 4), so `value()`
      ends a quoted value at the first quote no backslash escapes and drops a comment right after it. Tests first:
      `test_a_comment_right_after_the_closing_quote_ends_a_value_over_lines`,
      `test_a_comment_right_after_the_closing_quote_is_no_part_of_the_value` and
      `test_an_escaped_quote_on_one_line_keeps_its_backslash` (`A="b\"c"`, `A="b\"#c"` and `A="b\" # c"`).

      Verify: `uv run pytest tests/unit -q` passes, the ported `value()` cases of
      `test_a_value_is_read_as_a_run_reads_it_without_its_quotes_and_a_comment_after_it` unchanged
      (`git diff main -- tests/unit/test_files.py` prints nothing). Commit
      `Feature: end a quoted value where its splitter ends it`.

## 3. Documents

- [ ] 3.1 Record the change in the documents:
      - `docs/ARCHITECTURE.md` §13, a new row: `2026-12-19`, change `03`, sections `§12 OQ-1, §9`; decision:
        python-dotenv's `parse_stream` decides where a statement of a value file or a template ends, although the
        shapes of design.md Decision 3 read differently from the key tool's parser, where §12 said the key tool's
        parser stays; why: the owner chose to reuse python-dotenv (D8), every ported test and every template the five
        consumers commit reads the same, and no shape loses a line.
      - §9, the parser row: python-dotenv `parse_stream` decides where a statement ends; `ASSIGNMENT`, `value()`
        without escape decoding, the templates' rules and writing stay keyrotator's; the decoded escapes of a run
        named as a known difference (design.md Decision 4).
      - §12: OQ-1 answered by change 03 on 2026-12-19, adopted with the shapes of design.md Decision 3 (see §13); OQ-6
        recorded as a documented limit (design.md Decision 7), its answer per consumer in that consumer's adoption
        change, with `gh variable set` trimming a trailing line break too.
      - `docs/VENDOR-FACTS.md` §7, after the `gh variable set` line: "Source detail: without a terminal it reads all
        of stdin and **trims trailing `\r\n`** (`bytes.TrimRight(body, "\r\n")`), as `gh secret set` does", with the
        URL of design.md Decision 7.
      - `AGENTS.md` Code Structure: the `files.py` line names python-dotenv's statements and keyrotator's rules.
      - `CHANGELOG.md` `## Unreleased` / `### Added`: value files are read with python-dotenv; the shapes read as it
        reads them (ARCHITECTURE §12, OQ-1).

      Verify: `uv run pytest tests/unit/test_release_docs.py -q` passes; `grep -n "OQ-1" docs/ARCHITECTURE.md` shows
      the answer with change 03 in §12 and the row in §13; `grep -n "TrimRight" docs/VENDOR-FACTS.md` finds both
      lines; `grep -n "python-dotenv" AGENTS.md CHANGELOG.md` finds both lines. Commit
      `Docs: record how value files are read`.
- [ ] 3.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green. `uv run pre-commit run
      --all-files` passes too, and `uv run pytest tests/unit -q --cov=keyrotator` meets 00's floor of 90 %.

## Workflow follow-up

- 🖐 OQ-1 on real files: in each consumer's adoption change (ARCHITECTURE §11), the owner runs `keyrotator validate
  all` beside the key tool's `make keys-validate` on the owner's value files and compares the lines each names. A
  difference is reported as its shape, never its value, and reopens OQ-1.
- Archive the change after the pull request is merged (`/openspec-archive-change 03-dotenv-value-files`).

## Scenario coverage

01's ported tests keep their names and sit where 01's design (Decision 14) puts them.

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| core/value-files: A value file is read by name and its other lines by number | Names, a repeated name and lines that are not assignments | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_value_file_is_read_by_name_and_its_other_lines_by_number` (ported, unchanged) | 2.1 |
| core/value-files: A value file is read by name and its other lines by number | Five lines a run may read and keyrotator does not | `tests/unit/test_files_dotenv.py::test_five_lines_python_dotenv_reads_are_unreadable_here` | 2.1 |
| core/value-files: A value file is read by name and its other lines by number | A line that cannot be read is told once | `tests/unit/test_files_dotenv.py::test_a_line_that_cannot_be_read_is_told_once` | 2.1 |
| core/value-files: A value is read without its quotes and its comment | Quotes and comments | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_value_is_read_as_a_run_reads_it_without_its_quotes_and_a_comment_after_it` (ported, unchanged) | 2.3 |
| core/value-files: A value is read without its quotes and its comment | A comment right after the closing quote | `tests/unit/test_files_dotenv.py::test_a_comment_right_after_the_closing_quote_is_no_part_of_the_value` | 2.3 |
| core/value-files: A value is read without its quotes and its comment | An escaped quote on one line | `tests/unit/test_files_dotenv.py::test_an_escaped_quote_on_one_line_keeps_its_backslash` | 2.3 |
| core/value-files: A quoted value may span lines | A PEM block | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_quoted_value_that_spans_lines_is_one_value_with_its_line_breaks` (ported, unchanged) | 2.1 |
| core/value-files: A quoted value may span lines | A quote no line closes | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_quote_no_line_closes_cannot_be_read_and_the_lines_after_it_are` (ported, unchanged) | 2.1 |
| core/value-files: A quoted value may span lines | An escaped quote on an inner line | `tests/unit/test_files_dotenv.py::test_an_escaped_quote_on_an_inner_line_leaves_the_three_lines_apart` | 2.1 |
| core/value-files: A quoted value may span lines | An escaped quote on an inner line above another value | `tests/unit/test_files_dotenv.py::test_an_escaped_quote_on_an_inner_line_does_not_swallow_the_names_below` | 2.1 |
| core/value-files: A quoted value may span lines | A backslash before the first quote of a later line | `tests/unit/test_files_dotenv.py::test_a_backslash_before_the_first_quote_of_a_later_line_closes_no_value` | 2.1 |
| core/value-files: A quoted value may span lines | A comment right after the closing quote on a later line | `tests/unit/test_files_dotenv.py::test_a_comment_right_after_the_closing_quote_ends_a_value_over_lines` | 2.3 |
| core/value-files: A quoted value may span lines | Text after the closing quote on a later line | `tests/unit/test_files_dotenv.py::test_text_after_a_closing_quote_on_a_later_line_leaves_the_next_lines_readable` | 2.1 |
| core/value-files: A quoted value may span lines | A backslash before the quote on one line | `tests/unit/test_files_dotenv.py::test_a_backslash_before_the_quote_on_one_line_is_unreadable` | 2.1 |
| core/value-files: A quoted value may span lines | A backslash before the quote above a value over lines | `tests/unit/test_files_dotenv.py::test_a_backslash_before_the_quote_keeps_the_lines_below_readable` | 2.1 |
| core/value-files: One variable is written in place | A line beside a value that spans lines | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_line_is_replaced_whole_and_a_value_that_spans_lines_stays_whole_beside_it` (ported, unchanged) | 2.1 |
| core/value-files: One variable is written in place | Mode and link | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_linked_value_file_is_written_where_the_link_points_with_mode_600` (01's, unchanged) | 2.1 |
| core/value-files: One variable is written in place | An indented comment and a line of blanks | `tests/unit/test_files_dotenv.py::test_an_indented_comment_and_a_line_of_blanks_survive_a_write` | 2.1 |
| core/value-files: One variable is written in place | A line a backslash keeps from spanning | `tests/unit/test_files_dotenv.py::test_writing_beside_a_line_a_backslash_keeps_from_spanning_keeps_every_line` | 2.1 |
| core/value-files: One variable is written in place | A line an escaped quote on an inner line keeps apart | `tests/unit/test_files_dotenv.py::test_writing_beside_an_escaped_quote_on_an_inner_line_keeps_every_line` | 2.1 |
| core/value-files: A line is told by its own number after blank lines | An unreadable line below blank lines | `tests/unit/test_files_dotenv.py::test_an_unreadable_line_below_blank_lines_is_told_by_its_own_number` | 2.1 |
| core/value-files: A line is told by its own number after blank lines | A name no template lists below a comment | `tests/unit/test_files_dotenv.py::test_a_name_no_template_lists_below_a_comment_is_told_by_its_own_number` | 2.1 |
| core/value-files: A line is told by its own number after blank lines | A line split from a statement below blank lines | `tests/unit/test_files_dotenv.py::test_a_line_split_from_a_statement_below_blank_lines_is_told_by_its_own_number` | 2.1 |
| core/value-files: A quote closed before its value ends is unreadable | Text after a closing quote on one line | `tests/unit/test_files_dotenv.py::test_text_after_a_closing_quote_is_unreadable_and_never_printed` | 2.1 |
| core/value-files: A byte-order mark is not part of the first name | A file saved with a byte-order mark | `tests/unit/test_files_dotenv.py::test_a_byte_order_mark_is_no_part_of_the_first_name` | 2.1 |
| core/value-files: A byte-order mark is not part of the first name | A variable written into a file with a byte-order mark | `tests/unit/test_files_dotenv.py::test_a_variable_written_into_a_file_with_a_byte_order_mark_drops_it` | 2.1 |
| core/value-files: A byte-order mark is not part of the first name | A template saved with a byte-order mark | `tests/unit/test_files_dotenv.py::test_a_template_saved_with_a_byte_order_mark_lists_its_first_name` | 2.2 |
| core/value-files: A byte-order mark is not part of the first name | The template of a GitHub store saved with a byte-order mark | `tests/unit/test_files_dotenv.py::test_a_github_template_saved_with_a_byte_order_mark_keeps_its_first_kind` | 2.2 |
| core/value-files: CR LF ends a line as LF does | The text of a CR LF file with a line that cannot be read | `tests/unit/test_files_dotenv.py::test_a_cr_lf_text_reads_as_lf_with_its_own_line_numbers` | 2.1 |
| core/value-files: CR LF ends a line as LF does | Writing into a CR LF file | `tests/unit/test_files_dotenv.py::test_writing_into_a_cr_lf_file_adds_no_line_and_ends_each_in_lf` | 2.1 |
| core/value-files: A PEM pair keeps every line and its final line break | A generated PEM-shaped pair | `tests/unit/test_files_dotenv.py::test_a_generated_pem_pair_is_read_and_kept_byte_for_byte` | 2.1 |
