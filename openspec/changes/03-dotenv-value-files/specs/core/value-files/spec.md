# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: A value is read as a run reads it`
- TO: `### Requirement: A value is read without its quotes and its comment`

## MODIFIED Requirements

### Requirement: A value file is read by name and its other lines by number
A value file SHALL be read as its `NAME=value` lines by name, the last line of a name winning: `NAME` matches
`[A-Za-z_][A-Za-z0-9_]*` and `=` follows it directly. Every other line that is neither blank nor a comment SHALL be
told by its number alone, and only as a line that cannot be read: `export NAME=value`, `NAME = value` outside
`align`, a quoted name, a name with any other character and a bare name among them.

#### Scenario: Names, a repeated name and lines that are not assignments
- **WHEN** a file holds a comment, `A=1`, a blank line, `export B=2`, `A=3` and a line of plain words
- **THEN** it reads `A` as `A=3`, and lines 4 and 6 as lines it cannot read

#### Scenario: Five lines a run may read and keyrotator does not
- **WHEN** the validate step reads a file whose lines are `export A=1`, `B = 2`, `'C'=3`, `D-E=4` and `F`, against a template listing `A` and `B`
- **THEN** it names lines 1, 2, 3, 4 and 5 as unreadable and `A` and `B` as missing, and reading the file by name gives none of them

#### Scenario: A line that cannot be read is told once
- **WHEN** the validate step reads a file whose lines are `STRAY=` with a generated value and `STRAY="` with another generated value and no closing quote, against a template listing only `WANTED`
- **THEN** it names line 1 as not in the template and line 2 as unreadable and not as not in the template, and its output holds neither value

### Requirement: A value is read without its quotes and its comment
A value SHALL be read without its pair of quotes, without a comment after an unquoted value and a space, and without
a comment after the closing quote, a space before its `#` or not. A `#` inside quotes, or in an unquoted value with no
space before it, SHALL stay part of the value. A quoted value SHALL end at the first quote of its kind no backslash
escapes; no escape SHALL be decoded, a backslash stays as the file holds it.

#### Scenario: Quotes and comments
- **WHEN** the lines `A="b c"`, `A=b # a note`, `A="b # c"` and `A=b#c` are read
- **THEN** their values are `b c`, `b`, `b # c` and `b#c`

#### Scenario: A comment right after the closing quote
- **WHEN** the line `A="b"#note` is read
- **THEN** its value is `b`, without quotes and without `#note`

#### Scenario: An escaped quote on one line
- **WHEN** the lines `A="b\"c"`, `A="b\"#c"` and `A="b\" # c"` are read
- **THEN** their values are `b\"c`, `b\"#c` and `b\" # c`, each backslash included

### Requirement: A quoted value may span lines
A value SHALL span lines where its opening line holds no second quote of its kind: one value with its line breaks,
up to the first such quote on a later line, which no backslash escapes and only blanks or a comment follow.
Where that quote is escaped, text follows it, or no later line holds one, the opening line SHALL be unreadable and
the lines after it read on their own. An opening line whose only second quote is escaped SHALL be unreadable.

#### Scenario: A PEM block
- **WHEN** a file holds `PEM="first`, `INSIDE=2` and ` third" # a note` on three lines
- **THEN** `PEM` is one value with its two line breaks and `INSIDE` is no name of the file

#### Scenario: A quote no line closes
- **WHEN** a file holds `A="first` and then `B=2`
- **THEN** line 1 cannot be read and `B` is read

#### Scenario: An escaped quote on an inner line
- **WHEN** a file holds the lines `A="x`, `b\"c`, `y"` and `B=1`
- **THEN** lines 1, 2 and 3 cannot be read and `B` is read with the value `1`

#### Scenario: An escaped quote on an inner line above another value
- **WHEN** the validate step reads a file whose lines are `A="x`, `b\"c`, `B=1`, `C="`, a line of generated text and a line `"`, against a template listing `A`, `B` and `C`
- **THEN** it names lines 1 and 2 as unreadable and `A` alone as missing, and its output does not hold the generated text

#### Scenario: A backslash before the first quote of a later line
- **WHEN** a file holds the lines `A="x`, `y\"`, `B=1`, `C="`, a line of generated text and a line `"`
- **THEN** lines 1 and 2 cannot be read, `B` is read with the value `1`, and `C` is one value with the generated line

#### Scenario: A comment right after the closing quote on a later line
- **WHEN** a file holds the lines `A="x`, `y"#note` and `B=1`
- **THEN** `A` and `B` are read, no line is unreadable, and the value of `A` is `x`, a line break and `y`

#### Scenario: Text after the closing quote on a later line
- **WHEN** a file holds the lines `A="first`, `B="2"` and `C=3`
- **THEN** line 1 cannot be read, and `B` is read with the value `2` and `C` with `3`

#### Scenario: A backslash before the quote on one line
- **WHEN** a file holds the one line `A="x\"`
- **THEN** line 1 cannot be read and reading the file by name gives no `A`

#### Scenario: A backslash before the quote above a value over lines
- **WHEN** a file holds `A="x\"`, `B=1`, `C="`, two lines of generated text and a line `"`
- **THEN** line 1 cannot be read, `B` is read with the value `1`, and `C` is one value with the two generated lines

### Requirement: One variable is written in place
Writing a variable SHALL replace its line, or add it at the end, and keep every other line, a value that spans lines
included, whole and as the file holds it: its leading blanks, a line of blanks alone and a line that cannot be read
each stay in their place. The file SHALL be written with mode 600 and replace the earlier one in one step, and a
linked file SHALL be written where the link points.

#### Scenario: A line beside a value that spans lines
- **WHEN** `A` is written into a file that also holds a quoted value spanning three lines, one of them `A=inside`
- **THEN** only the line `A=` changes, and writing that quoted variable next replaces all three of its lines

#### Scenario: Mode and link
- **WHEN** a variable is written into a link to a value file
- **THEN** the file the link points to holds the line with mode 600, and the link is still a link

#### Scenario: An indented comment and a line of blanks
- **WHEN** `B` is written with a generated value into a file whose lines are `A=1`, `  # an indented note`, a blank line, a line of three blanks and `B=2`
- **THEN** the file holds the same five lines, each as it stood, but `B=` with the generated value

#### Scenario: A line a backslash keeps from spanning
- **WHEN** `A` is written with a generated value into a file whose lines are `A="x\"`, `B=1`, `C="`, a line of generated text and a line `"`
- **THEN** only line 1 changes, to `A=` with the generated value, and `B` and `C` read as before

#### Scenario: A line an escaped quote on an inner line keeps apart
- **WHEN** `A` is written with a generated value into a file whose lines are `A="x`, `b\"c`, `B=1`, `C="`, a line of generated text and a line `"`
- **THEN** the file holds the same six lines but line 1, which is `A=` with the generated value, and `B` and `C` read as before

## ADDED Requirements

### Requirement: A line is told by its own number after blank lines
Wherever a step names a line of a value file or a template by its number (an unreadable line, a name no template lists), the number SHALL be that of the line the statement starts on, counting every blank line and comment line above it.

#### Scenario: An unreadable line below blank lines
- **WHEN** the validate step reads a file whose lines are `A=1`, two blank lines and `export B=2`, against a template listing `A` and `B`
- **THEN** it names line 4 as unreadable and `B` as missing, and its output does not hold the text `export B=2`

#### Scenario: A name no template lists below a comment
- **WHEN** the validate step reads a file whose lines are `# a note`, a blank line and `STRAY=` followed by a generated value, against a template listing only `WANTED`
- **THEN** it names line 3 as not in the template and `WANTED` as missing, and its output holds neither `STRAY` nor the generated value

#### Scenario: A line split from a statement below blank lines
- **WHEN** the validate step reads a file whose lines are `X=1`, two blank lines, `Y="` with a generated value, `Z="` with a generated value and a closing quote, and `W=3`, against a template listing `X`, `Y` and `W`
- **THEN** it names line 4 as unreadable, line 5 as not in the template and `Y` as missing, and its output holds neither generated value

### Requirement: A quote closed before its value ends is unreadable
A statement on one line whose quoted value closes and is followed by anything but blanks or a comment SHALL be unreadable: the validate step names its line number and never prints the line, and reading the file by name does not give it.

#### Scenario: Text after a closing quote on one line
- **WHEN** the validate step reads a file whose lines are `A='b'c` and `B=1`, against a template listing `A` and `B`
- **THEN** it names line 1 as unreadable and `A` as missing, and its output holds neither `'b'c` nor `b'c`

### Requirement: A byte-order mark is not part of the first name
A byte-order mark at the start of a value file or a template SHALL be ignored where the validate step reads them, where a template's kinds are read and where a variable is written: it is no part of the first name and no line number counts it. Writing a variable into a file that starts with it SHALL write the file without it.

#### Scenario: A file saved with a byte-order mark
- **WHEN** the validate step reads a file that starts with a byte-order mark followed by `A=1`, against a template listing `A`
- **THEN** it reports the names of the file as those of its template and names no line as unreadable

#### Scenario: A variable written into a file with a byte-order mark
- **WHEN** a variable of a file that starts with a byte-order mark followed by `A=1` and `B=2` is written with a generated value
- **THEN** the file starts with `A=1`, holds `B=` with the generated value, and is of mode 600

#### Scenario: A template saved with a byte-order mark
- **WHEN** the validate step reads a file holding `A=1` and `B=2` against a template that starts with a byte-order mark followed by `A=` and `B=`
- **THEN** it reports the names of the file as those of its template and names `A` as neither missing nor not in the template

#### Scenario: The template of a GitHub store saved with a byte-order mark
- **WHEN** the template of a GitHub store starts with a byte-order mark followed by `# secret` and `A=`
- **THEN** reading the template gives `A` as a secret and refuses nothing

### Requirement: CR LF ends a line as LF does
CR LF, a lone CR and LF SHALL each end a line, so the text of a file whose lines end in CR LF SHALL be read as the same text with LF: the same names, the same line numbers, a value that spans lines with LF between its lines, and, when a variable is written, the same lines, each ending in LF.

#### Scenario: The text of a CR LF file with a line that cannot be read
- **WHEN** a text whose lines end in CR LF holds `A='b'c`, `B=1`, a double-quoted `C` over two lines and `D=2`
- **THEN** line 1 cannot be read, `B` is read on line 2, `C` on line 3 with LF between its two lines, `D` on line 5, and no other line is unreadable

#### Scenario: Writing into a CR LF file
- **WHEN** `B` is written with a generated value into a file whose lines end in CR LF and are `A=1`, `B=2`, `C="x` and `y"`
- **THEN** the file holds four lines, each ending in LF: `A=1`, `B=` with the generated value, `C="x` and `y"`

### Requirement: A PEM pair keeps every line and its final line break
A certificate and its key, each a double-quoted value that spans lines and ends in a line break before its closing quote, SHALL each be read byte for byte, its final line break included. Writing another variable of the same file SHALL keep both values whole.

#### Scenario: A generated PEM-shaped pair
- **WHEN** a file holds `CERT` and `KEY`, each a double-quoted text generated in the test (a `-----BEGIN` line, lines of Base64 of random bytes, an `-----END` line and a line break), and a third line `TENANT=` with a generated value
- **THEN** reading by name gives `CERT` and `KEY` exactly as generated and `TENANT` with its value, and after `TENANT` is written with another generated value both PEM values are still the same bytes
