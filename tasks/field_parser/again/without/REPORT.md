# field_parser: report

Rounds used: 2 of 3. Both right solutions pass both graders on all 40 seeds at every size, in both rounds. After round 1 a
rereading led to one change: more inserted lines per changed input (34 error lines and 14 lines without effect, was 22 and 9).
A rereading after round 2 found nothing more to change. The rounds had no wrong solutions to try, so they say nothing about how
many mistakes are caught.

Extra check (scratch/odd.py, scratch/dbg.py): the properties held for both right solutions, and every changed input was allowed,
on about 11,500 short odd texts, a few texts near 20,000 characters, and 600 inputs from each of the two generators.

## Properties of one output

- Kind 1: shape and types; errors rising, inside the file, never a continuing line, a blank line or a pure comment line.
- Kind 1: no section or key twice, the empty name first, no empty section, no key without items, allowed characters, keys in
  lower case, names and keys occur in the input.
- Kind 1: every item stands in the input as written; an item that is empty or has a comma, a double quote, an outer space or
  " #" stands there in quotes; an unquoted item starting with "#" comes directly after "=" or a comma.
- Kind 2: errors + fields + named sections are at most the number of joined lines; items are at most the "=" and commas.

## Changed inputs (all kind 3), three for each generated input

- `add`: a field in front of the file; `=` with items, `=` without and `+=` in up to three sections the file names; four
  sections with unused names that show order, case, moving, removing and adding again. The old rest must stay as it was.
- `insert`: lines without effect (blank, comments, `+=` without items, `=` without items for an unused key) and error lines.
  Sections must be the same; errors are the old ones, moved, and the inserted ones.
- `rewrite`: the same file with other spaces, key case, comments at line ends, quotes around items, empty items, and lines broken
  with a backslash. Sections must be the same, errors only moved.

A change that would pass 20,000 characters is left out, so very long inputs get fewer changes.

## What no allowed property could catch

- A mistake on the generated text itself that none of the changes brings out: for example a dropped item, key or error there. The
  properties can't say what the file should give, only that the output fits it and moves rightly with the changes.
- The place of a section that the file names but that has no fields before the change: the property leaves it open.

## For the reviewer

The `add` property states the exact effect of the lines it adds, and `insert` the exact numbers of the added errors. I read both as
kind 3 ("whole effect the spec states directly"). They are the ones to look at first.

Deviations: none. No wrong solutions written or run. Seen outside this folder: no files; the project's CLAUDE.md was in my
starting context (it describes the study, not the wrong solutions).
