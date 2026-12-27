# field_parser

Rounds used: 1 of 3. Both right solutions pass both graders on 40 of 40 seeds at 5, 20, 50 and 200 inputs. The folder has no
made-up bugs, so nothing is known here about how many wrong solutions are caught. Going through the spec before the round left
nothing I would still change, so I stopped after it.

Before the round, the right solutions also passed on 25,000 short random strings of quotes, commas, `#`, backslashes, brackets
and line feeds, with all changes; every changed input was allowed (`scratch/fuzz.py`).

## Inputs

`generate` gives a file of about 40 lines (median 38 in 1,000), with 2 to 4 sections and 4 to 8 keys: fields, headers, skipped
lines and wrong lines, many of them continued. About 3% have four times as many lines, and 2% are long files of one kind.

## Properties of one output (`check`)

- Kind 1: shape and types; errors rising, and only at first lines that are not blank or a comment; sections and keys not
  repeated; the empty name first; no section without keys, no key without items; names and lower-case keys occur in the input
  and hold allowed characters; every item occurs in the input, in quotes if it could only stand there quoted.
- Kind 1, bounds: no more keys than field lines, no more items than their equals signs and commas have room for.
- Kind 2: none.

## Changes (`changes`, `compare`), all kind 3, up to four per input

- `same meaning`: other spaces, comments, key case, empty items, continued lines, a backslash at the end of the file, and added
  lines without effect. The sections stay the same, the errors move with their lines.
- `wrong lines`: 26 lines that break a rule, put between the others. Their numbers join the errors, nothing else changes.
- `new sections`: two sections whose names differ only in case, added at the end. They come last and hold the items written
  into them.
- `edits`: a field with a new key at the front, and `=`, `+=` and an empty `=` under headers used before. The earlier output must
  change by just the effect the spec gives each line.

A reviewer may want to look hardest at the last two: `new sections` compares the added sections with the items that were written
into them, and `edits` applies up to six added lines, one after another, to the earlier output.

## What no allowed property catches

- A mistake that treats an input and its changes in the same way, in a line that no change touches in kind: for example a
  valid line of the original file wrongly left out of both outputs. Saying what that line should give is working out the answer.
- The place of a section that had no keys before an edit gave it some: the earlier output does not show it, so it is left open.
  `new sections` does test the order of a section whose first header had no fields.

## Deviations

None. The first tries with `--right` showed two faults in my own changes (a line listed as wrong that was right, and a comment
added where its space is removed); both were fixed before the round. No wrong solutions were written or run.

I opened nothing outside this folder. The project's CLAUDE.md files were in my context from the start.
