<!-- reviewed: sha256:b119bb3b18f57764 -->
# Review: 03-dotenv-value-files, round 3
Reviewed: proposal.md (99), design.md (322), specs/core/value-files/spec.md (174), tasks.md (180), .openspec.yaml (3), and the round-2 review.md (73). For context: openspec/config.yaml (61), docs/TESTING.md (46), docs/ARCHITECTURE.md §9 to §13 (L250-313), AGENTS.md Code Structure (L86-110), .pre-commit-config.yaml (77), pyproject.toml (L1-110), the CHANGELOG.md headings, docs/VENDOR-FACTS.md §7 (grep), scripts/validate_specs.py (grep), 01-core-port specs/core/value-files/spec.md (219), and 01's tasks, proposal and design (grep). From ../../RES/post-dualezustellung-sdk: scripts/key_tool.py (constants L246-260, `kinds`/`statements`/`assignments`/`value`/`numbers` L1286-1377, `write_variable` L1517-1536, `names_of`/`validate_place`/`shaped`/`align_place` L1988-2143), and python-dotenv 1.2.4 `dotenv/parser.py` (192) with its `py.typed` from that repo's .venv.
Prior round: REVISE with two Majors (an escaped quote on a later line swallows names; the pre-commit mypy hook lacks python-dotenv) and four Nits.

## Findings
### N1 [Nit] The backslash-parity rule and one THEN have no test
Where: design.md:101-103 (rule 3, third condition); tasks.md:58-65
Problem: Rule 3 accepts a last row whose first quote follows an even number of backslashes. For `A="x`, `y\\"`, both the key tool and python-dotenv read `A` over two lines with the value `x`, LF, `y\\`. No listed test puts an even run of backslashes before the closing quote of a value over lines. An implementation that treats any backslash before the quote as an escape would pass every test and make such a value unreadable, which contradicts rule 3.

Separately, task 2.1 describes `test_a_backslash_before_the_quote_keeps_the_lines_below_readable` as checking only "`B` read, `C` one value over its lines". The THEN of its scenario (spec.md:86) also says line 1 cannot be read.
Required change: Add `A="x`, `y\\"`, `B=1` to a 2.1 test: `A` read over two lines with its value ending in two backslashes, `B` read, no line unreadable. Add "line 1 unreadable" to the parenthetical of the second test.

### N2 [Nit] The lists of changed digests and of shapes miss two inputs
Where: design.md:303-304 (Risks); design.md:311-313 (Migration Plan); proposal.md:49-54 ("Five shapes"); tasks.md:111-115 and 126-127 (the §13 and CHANGELOG text of 3.1)
Problem: Risks and Migration say a digest changes only for a key held in row 1, 2 or 4. Two more inputs change one:
- Row 3: a line the key tool read (value `'b'c`) is now unreadable, so a key held that way gets no digest.
- Decision 4's `QUOTED` changes a value that the table does not list. `A="b\" # c"` was read as `b\` and is now read as `b\" # c`. The proposal's "five shapes" leave this out, and so do the §13 row and CHANGELOG line that task 3.1 writes from them.

Both behaviours are specified and tested. Only the summaries are incomplete.
Required change: Name row 3 in Risks and in the Migration Plan. Add the `A="b\" # c"` value change to the Decision 3 table (row 7) or to the proposal's list, so the records 3.1 writes are complete.

### N3 [Nit] §9's "Why" will still say the statement parser is deleted
Where: tasks.md:116-118 (3.1, the §9 bullet); docs/ARCHITECTURE.md:257; proposal.md:24-27
Problem: The Why column of §9 says "deletes the statement parser". After this change, rule 3 still holds the key tool's span rule: `OPENING`, the scan of the inner rows, and the parity check on the closing quote. Rule 4 also parses again after each split. Task 3.1 rewrites what the row says is taken from python-dotenv, but not its Why. The proposal also says, in one sentence, that the search "is deleted" and that "its rule stays".
Required change: Have 3.1 rewrite the Why as well. For example: python-dotenv decides one-line errors, where a quoted value ends, and the byte-order mark; keyrotator keeps the key tool's span rule so that no line is swallowed.

### N4 [Nit] Spec wording for an opening line with several escaped quotes
Where: spec.md:50
Problem: "An opening line whose only second quote is escaped SHALL be unreadable" does not cover `A="x\"y\"`, where every second quote is escaped. Rules 3 and 4 make that line unreadable, but the spec does not say so.
Required change: Write "An opening line whose every second quote of its kind is escaped SHALL be unreadable."

## Previous findings
- M1 (round 2): fixed. Option (a) is applied throughout:
  - Rule 3 adds the inner-row condition and the parity of the closing quote; rule 4 lists both.
  - The Goals, the table note, the proposal and the requirement text are aligned.
  - Three scenarios and four tests are added, and the six-line file is written and validated.
  - I traced python-dotenv 1.2.4's grammar against rule 3. A readable statement over several lines now spans exactly the key tool's rows. A line ending in a backslash cannot carry an escape over into the next row's quote. Every other statement over several lines is split to its first row, so the §13 claim "no shape loses a line" now holds.
- M2 (round 2): fixed. Task 2.1 adds `python-dotenv==…` to the mypy hook in the same commit as the import, verified by `uv run pre-commit run mypy --all-files`, and Impact lists `.pre-commit-config.yaml`. The hook checks only `keyrotator` and the planner guard (`.pre-commit-config.yaml:27-30`), so the test import in 1.2 does not trip it. python-dotenv ships `py.typed`.
- N1 (round 2): fixed. Rule 3 matches `OPENING` on the first row without outer blanks, tested by `test_an_indented_opening_line_opens_a_value_over_lines`.
- N2 (round 2): fixed. The spec covers only validate, `kinds` and a write, and the Non-Goals and Decision 6 say there is no promise for `align`.
- N3 (round 2): fixed. Rule 1 does not call `parse_stream` for no rows, and the CR LF write test covers an empty file and `statements("")`.
- N4 (round 2): fixed. Row 4 lists `A="x\"y` with the key tool's value `"x\"y`.

Scenario coverage: the spec has 31 scenarios and the table has 31 rows, one for each. Every test is named in the task that makes it pass, and every name matches 01's tasks or task 2.1, 2.2 or 2.3.
- 13 tests fail on the key tool's parser: told once, the comment right after the quote on one line and on a later line, the escaped quote on one line, a backslash before the first quote of a later line, the backslash before the quote on one line and above a value over lines, a quote closed early, the four byte-order-mark tests, and the CR LF text.
- The other 18 pin behaviour, and each fails under a specific wrong splitter:
  - Without the inner-row condition: both escaped-inner-line reads and the write beside them.
  - Without the `OPENING` condition: the backslash write.
  - Without rule 4: text after the closing quote on a later line.
  - Numbering by `original.line`: the three line-number tests.
  - Dropping raw blanks: the indented comment and line of blanks.
  - Calling `parse_stream` on an empty text: the empty-file part of the CR LF write.
  - Changing a value's bytes: the PEM pair.
  - A wrong `QUOTED` or `write_variable`: the six ported or 01 tests.

## Summary
The revision fixes both Majors and all four Nits of round 2. The splitter is now fully decided: python-dotenv finds the boundaries, the key tool's span rule decides when a value runs over lines, and the result matches the key tool everywhere except the six rows named in the table. The tests cover the rows that differ. What remains is documentation and one missing test: the parity case, the two inputs missing from the digest and shape lists, and §9's stale "deletes the statement parser". None of these blocks.

VERDICT: APPROVE
