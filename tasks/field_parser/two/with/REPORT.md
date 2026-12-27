# Report: field_parser

Rounds used: 1 of 3. The stop condition was met in round 1, so nothing was changed after it.

## What still gets past (seeds out of 40)

| bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| comment_start | 0 | 0 | 0 | 0 |
| error_effect | 0 | 0 | 6 | 0 |
| error_missed | 2 | 0 | 2 | 0 |
| join_spaces | 0 | 0 | 0 | 0 |
| line_number | 0 | 0 | 0 | 0 |
| section_list | 0 | 0 | 0 | 0 |
| set_place | 2 | 0 | 8 | 0 |

Both right solutions pass on 40 of 40 seeds at every size.
At 50 inputs, still past: hardened error_effect 1, error_missed 2, set_place 1; targeted set_place 1.
At 5 inputs several bugs get past often: hardened set_place 27, error_effect 26, error_missed 19.

## Properties

One generated input normally comes with four changed ones (a change is left out if it doesn't fit or gets too long).

- `check`, kind 1: shape; errors rising and in range, never on a continuing or visibly blank line; allowed names and keys, keys
  in lower case, each once; the empty name only first; no empty sections or keys; every name, key and item stands in the text,
  and an item that needs quotes stands there in quotes.
- `check`, kind 2: keys + named sections + errors are at most the lines; items are at most the commas and equals signs.
- `layout`, kind 3: line breaks with a backslash, spaces, comments, empty items and the case of keys are changed. The
  sections stay the same and the errors only move.
- `lines`, kind 3: lines without effect and lines with an error are put in. The sections stay the same, the errors move, and
  the new errors are listed.
- `set`, kind 3: an earlier section is opened again at the end of the file and some keys are set, added to or removed. Only
  they change, as "Setting keys" states.
- `new`, kind 3: a new first line with a new key, and new sections at the end. They come first and last; the rest stays.

For the reviewer:
- `set` and `new` fix the output for the changed input from the output for the old input and the added lines. I read this as
  the exception for kind 3 (the spec states the whole effect of an added line). They are the properties closest to the limit.
- `check`, `set` and `lines` read a little of the text (joining lines, finding headers and keys). In `check` this is for the facts
  that something stands in the text; in the others it only chooses what to change.

## What no allowed property could catch

Nothing in set A. In general, a mistake that shows only in how the original lines are read, and is the same before and after every
change, passes unless the added lines contain the same construct.

## Deviations and checks

- None from the rules that I know of. No wrong solution was written, and set A was run only by the tool's round.
- `scratch/fuzz.py` tried the two right solutions on 10,043 inputs (random character soup and generated ones) with their changes:
  no property and no reference check rejected them, and every changed input was allowed.
- Nothing outside this folder was opened, listed or searched, apart from running the Python named in the brief (and one
  call to `python3` for an empty throwaway script).
