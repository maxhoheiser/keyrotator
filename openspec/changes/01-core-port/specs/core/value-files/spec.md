# Spec Delta

## Purpose

Reading and writing the value files of a checkout and their templates: lines by name, values as a run reads them,
which line is a secret, one variable written in place, and `align`, which writes a file anew in its template's
layout without losing a line.

## ADDED Requirements

### Requirement: A value file is read by name and its other lines by number
A value file SHALL be read as its `NAME=value` lines by name, the last line of a name winning. Every other line that
is neither blank nor a comment SHALL be told by its number alone.

#### Scenario: Names, a repeated name and lines that are not assignments
- **WHEN** a file holds a comment, `A=1`, a blank line, `export B=2`, `A=3` and a line of plain words
- **THEN** it reads `A` as `A=3`, and lines 4 and 6 as lines it cannot read

### Requirement: A value is read as a run reads it
A value SHALL be read without its pair of quotes, and without a comment that follows an unquoted value or the
closing quote after a space; a `#` inside quotes or without a space before it SHALL stay part of the value.

#### Scenario: Quotes and comments
- **WHEN** the lines `A="b c"`, `A=b # a note`, `A="b # c"` and `A=b#c` are read
- **THEN** their values are `b c`, `b`, `b # c` and `b#c`

### Requirement: A quoted value may span lines
A value SHALL span lines where its quote is not closed on its own line: it is one value with its line breaks, up to
the first later line that ends in that quote. A quote no later line closes SHALL make its line unreadable, and the
lines after it SHALL be read on their own.

#### Scenario: A PEM block
- **WHEN** a file holds `PEM="first`, `INSIDE=2` and ` third" # a note` on three lines
- **THEN** `PEM` is one value with its two line breaks and `INSIDE` is no name of the file

#### Scenario: A quote no line closes
- **WHEN** a file holds `A="first` and then `B=2`
- **THEN** line 1 cannot be read and `B` is read

### Requirement: A space before the equals sign is read by align alone
A line `NAME = value` SHALL be a line no step can read, except `align`, which SHALL read it as `NAME=value`; a line
inside a quoted value SHALL never be read so.

#### Scenario: Read only where asked
- **WHEN** a file holds `A = 1` and a quoted value whose second line is `C = 2`
- **THEN** a step reads line 1 as unreadable, and `align` reads it as `A=1` and leaves the quoted value whole

### Requirement: A placeholder is not filled
A value SHALL count as not filled when it is empty or holds `change-me` or a `<...>` anywhere in it.

#### Scenario: Placeholders
- **WHEN** the values are empty, `change-me`, `<the-account>` and a database URL whose host is `<host>`
- **THEN** none of them is filled

#### Scenario: Values
- **WHEN** the values are `0`, an https URL and a database URL with a generated password
- **THEN** each of them is filled

### Requirement: A template says which line is a secret
In a template, the `# secret` or `# variable` line above a name SHALL say how a store keeps it, a commented name
included, and a `# ---` line SHALL start a section under neither. A name under neither SHALL be refused, naming it.

#### Scenario: Two sections
- **WHEN** a template has a section with `# secret`, `A`, `#B`, `# variable`, `C` and a second section with `# secret`, `D`
- **THEN** `A`, `B` and `D` are secrets and `C` is a variable

#### Scenario: A name under neither word
- **WHEN** a name follows a `# ---` line with no `# secret` or `# variable` after it
- **THEN** reading the template fails with "puts <name> under neither"

### Requirement: A template lists the names to fill and those a file may leave out
A template SHALL list a name a file must hold as `NAME=...` and one a file may hold or leave out as `#NAME=...`; a
name listed both ways SHALL be one to fill.

#### Scenario: Required and optional names
- **WHEN** a template holds `A=1`, `#B=2`, `# C=3` and `#A=4`
- **THEN** `A` is to fill, `B` may be left out, and `C` is no name

### Requirement: Where a value file's template is
A value file `.env.<name>` SHALL be filled from `env.example.<name>` in the templates folder of the settings, and
from the template its place names where its place names one.

#### Scenario: The rule alone
- **WHEN** no place names a template for `.env.github.ci`
- **THEN** its template is `env.example.github.ci`

#### Scenario: A place names its template
- **WHEN** the place of `.env` names `env.example.local`
- **THEN** the template of `.env` is `env.example.local`

### Requirement: One variable is written in place
Writing a variable SHALL replace its line, or add it at the end, and keep every other line, a value that spans lines
included, whole. The file SHALL be written with mode 600 and replace the earlier one in one step, and a linked file
SHALL be written where the link points.

#### Scenario: A line beside a value that spans lines
- **WHEN** `A` is written into a file that also holds a quoted value spanning three lines, one of them `A=inside`
- **THEN** only the line `A=` changes, and writing that quoted variable next replaces all three of its lines

#### Scenario: Mode and link
- **WHEN** a variable is written into a link to a value file
- **THEN** the file the link points to holds the line with mode 600, and the link is still a link

### Requirement: align writes a file in its template's layout
`align` SHALL write a value file anew with the sections, comments and order of its template, each name of the template
holding the file's line. It SHALL show what changes by the template's names and by line numbers, never a value, ask
once for the file, keep the file as it was beside it as `<file>.before-align`, and write both with mode 600.

#### Scenario: A file in another order with a line of its own
- **WHEN** `align local-test` meets a file in another order with a comment of its own and a name the template lacks, and the answer is yes
- **THEN** the file follows the template, the extra name stands at the end, the copy holds the file as it was, and
  the output names 2 names, line 1 and 1 comment and holds no value

#### Scenario: The sections of a GitHub store's template
- **WHEN** the file of a GitHub store is aligned
- **THEN** its `# --- `, `# secret` and `# variable` lines are the template's and the lines it lacked are added as
  the template has them

### Requirement: Without a yes nothing is written
`align` SHALL write neither the file nor its copy unless the answer to its question is `yes`.

#### Scenario: No answer
- **WHEN** the question of `align` gets no answer
- **THEN** the file is unchanged, no copy exists, and the output says nothing was written

### Requirement: A line the file lacks keeps the template's placeholder
A name the template wants and the file lacks SHALL be written with the template's placeholder and named as added; a
commented line of the template SHALL give way to the file's line of that name.

#### Scenario: A missing name and an optional one the file holds
- **WHEN** a file holds `API_OPTION=2` and `API_BASE_URL`, and its template has `API_TOKEN=change-me` and `#API_OPTION=1`
- **THEN** the new file holds `API_TOKEN=change-me` and `API_OPTION=2`, and the output names `API_TOKEN` as added

### Requirement: align writes NAME=value
`align` SHALL write a line `NAME = value` as `NAME=value`, name it by its template name or line number, and keep a
quoted value that spans lines whole, its inner lines untouched.

#### Scenario: Loose lines and a value over lines
- **WHEN** a file holds `API_TOKEN = "` opening a quoted value over three lines and `API_BASE_URL  =  https://...`
- **THEN** both become `NAME=value`, the inner lines are unchanged, the output names both, and `validate` passes after

### Requirement: Lines no template lists stand at the end
A name the template does not list and a line that cannot be read SHALL stand at the end, as they are, under the
heading `# --- Not in the template: delete what nothing reads`, and SHALL be told by line number, never printed.

#### Scenario: Unreadable lines
- **WHEN** a file holds `export A=<value>` on line 2 and `  a note = <value>` on line 4
- **THEN** both stand after the heading as they were, and the output says "AT THE END, it cannot be read: line: 2, 4" and holds neither value

### Requirement: A name the file holds more than once becomes one line
Of a name the file holds more than once, `align` SHALL keep the last line that is filled; where the filled lines hold
different values it SHALL say so by the name and its line numbers, and the copy SHALL hold the others.

#### Scenario: One filled line and a placeholder
- **WHEN** a file holds `API_TOKEN` filled and later `API_TOKEN=change-me`
- **THEN** the new file holds the filled line and the output says "ONE LINE NOW, the file has it more than once: API_TOKEN"

#### Scenario: Two different values
- **WHEN** `API_TOKEN` is filled on lines 2 and 4 with different values and an unlisted name on lines 3 and 5
- **THEN** the last of each is kept, the output names "API_TOKEN (line 2, 4); line 3, 5", and the copy holds both earlier lines

### Requirement: drop leaves out the lines no template lists
With `--drop`, `align` SHALL leave out the names the template does not list and the lines it cannot read, say so by
line number, and keep them in the copy. `--drop` SHALL be a flag of `align` alone.

#### Scenario: Dropped lines
- **WHEN** `align local-test --drop` meets a name the template lacks on line 1 and an unreadable line 3
- **THEN** neither is in the new file, the copy holds both, the output says "LEFT OUT" for each, and `validate` passes

#### Scenario: Another command with drop
- **WHEN** `validate --drop` and `cycle --drop` are run
- **THEN** each exits 1 and says "--drop is no flag of this command" on standard error

### Requirement: The copy holds every line left out and is never overwritten
A copy that is already there SHALL never be overwritten: a later `align` SHALL go on where that copy holds every line
the run leaves out, and SHALL be refused, writing nothing and asking nothing, where it does not.

#### Scenario: A later run with drop
- **WHEN** `align` ran with a yes and `align --drop` runs next with a yes
- **THEN** the copy is still the first file, and the question and output say it holds every line left out

#### Scenario: A line added since the copy was made
- **WHEN** a line was added after the first `align` and `align --drop` would leave it out
- **THEN** it exits 1 naming the copy as still there with "delete it first", and file and copy are unchanged

#### Scenario: A copy from elsewhere
- **WHEN** a copy holding other text is there and the file has a comment of its own
- **THEN** `align` exits 1 with "delete it first", asks nothing and changes neither file

### Requirement: A file laid out already is left alone
`align` SHALL leave a file that is laid out as its template already as it is, ask nothing and make no copy.

#### Scenario: A second run
- **WHEN** a file was aligned, its copy deleted, and `align` runs again
- **THEN** it says the file is laid out already, asks nothing and makes no copy

### Requirement: A result that would read differently is refused
`align` SHALL read its result before it writes, and SHALL refuse, writing nothing and asking nothing, a result whose
lines would read differently than the file's in the new order.

#### Scenario: A quote that would close another line
- **WHEN** a file's unclosed quote on line 1 would be closed by a later line once the lines between have moved
- **THEN** `align` exits 1 saying the lines would not read as they do now, and nothing is written or asked

### Requirement: A missing file is made from its template after a yes
`align` SHALL offer to make a value file that is not there from its template, write it with mode 600 on a yes, and
make nothing otherwise.

#### Scenario: No, then yes
- **WHEN** `align github-pr-review` runs twice for a missing file, first without and then with a yes
- **THEN** the first makes nothing and says so, and the second writes the template with mode 600 and names `validate`

### Requirement: Without a word align goes over every place
`align` without a word SHALL go over every place of the Config, ask once for each file, and end naming `validate all`.

#### Scenario: Every place, no answer
- **WHEN** `align` runs with no word on four places and gets no answer
- **THEN** it asks four questions, changes no file and ends with "align: done. Next: `validate all`."
