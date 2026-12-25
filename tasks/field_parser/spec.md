# Field parser

A field file is a small text file with settings: named sections that hold keys, each with a list of items. The parser
turns the text into sections and reports the lines it can't read.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"text": str}

`text` holds the whole file. It has at most 20,000 characters and may be empty. Its characters are the printable ASCII
characters, from the space to `~`, and the line feed, which separates lines. There are no tabs and no carriage returns,
and no line ends in two backslashes.

A file looks like this:

    # printer settings
    [tray-1]
    paper = a4, letter
    label = "Main tray, left"

## Lines

A line whose last character is a backslash is continued on the next line. The backslash and the spaces at the start of the
next line are removed, and the two are joined into one line. The joined line is continued in turn if the next line ends
in a backslash too. A backslash at the end of the last line of the file is only removed. Backslashes anywhere else are
ordinary characters.

Lines are joined before anything else in the file is looked at, comments and quotes included.

Lines are numbered from 1 as they stand in the file. A joined line has the number of the first of its lines.

## Comments

Quoted text runs from a double quote to the next double quote on the line. A `#` outside quoted text starts a comment if it
is the first character of the line or comes directly after a space. The comment runs to the end of the line and is
removed. Any other `#` is an ordinary character.

Spaces at the start and end of what remains are removed. If nothing is left, the line is blank and is skipped.

## Section headers

A line that starts with `[` is a section header. It must end with `]`, and what stands between the two, without spaces at
its start and end, is the name of the section. Names are case-sensitive: `[Tray]` and `[tray]` are two sections.

The fields that follow belong to that section, up to the next section header. A header whose name was used before goes on
with the earlier section. Fields before the first header belong to a section whose name is the empty string.

## Fields

Every other line is a field. The first `=` on the line ends the key. If the character directly before it is a `+`, that
character is part of the operator, which is then `+=` instead of `=`. Spaces at the start and end of the key are removed.
Keys are not case-sensitive and are turned into lower case.

What follows the `=` is the value, a list of items separated by commas. Commas in quoted text don't separate items. Spaces
at the start and end of each item are removed.

An item that starts with a double quote must end with another one, and those two are not part of the item. Between them, two
double quotes in a row stand for one double quote, a single one is not allowed, and everything else, spaces included, is
kept as it is. An item that doesn't start with a double quote can't contain any.

Items with nothing in them are left out, unless they are quoted: `""` is an item, the empty string.

## Setting keys

`=` gives the key the items of this line and drops the ones it had. The key is then the last one of its section, even if it
had an earlier place before. If the line has no items, the key is removed from the section.

`+=` adds the items to the end of the ones the key has, and the key keeps its place. If the section doesn't have the key,
`+=` works like `=`. If the line has no items, `+=` changes nothing.

## Errors

A line is an error if it is neither blank nor a header nor a field that follows the rules above. Names of sections and keys
must have at least one character and may hold only letters, digits, `-`, `_` and `.`; a header or field with any other name
or key is an error too.

A line with an error has no effect at all. After a header with an error, the fields still belong to the section before it.

## Output

    {"sections": [{"name": str, "fields": [{"key": str, "items": [str, ...]}, ...]}, ...],
     "errors": [int, ...]}

- `sections` is in the order in which the names first came up in the file, with the section of the empty name first.
  Sections that have no keys at the end of the file are left out.
- `fields` holds the keys of the section in their order.
- `errors` holds the numbers of the lines with an error, lowest first.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
