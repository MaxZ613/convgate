# field_parser

Rounds used: 1 of 3. Done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right
solutions pass on all 40. The files were not changed after the round.

## Bugs that still get past (seeds of 40)

| bug | targeted, 20 | hardened, 20 | either, 200 |
|---|---|---|---|
| comment_start | 0 | 1 | 0 |
| error_effect | 1 | 5 | 0 |
| error_missed | 3 | 5 | 0 |
| join_spaces | 0 | 0 | 0 |
| line_number | 0 | 0 | 0 |
| section_list | 1 | 12 | 0 |
| set_place | 2 | 17 | 0 |

At 50 inputs the hardened grader still lets through section_list on 1 seed and set_place on 5.

## Properties

Facts about one output (`check`):
- kind 1: shape and types; errors rising, inside the file, never on a continuation, blank or comment line; section names
  unique, allowed, in the file, the empty one first; keys unique, lower case, allowed, in the file; no empty sections or
  keys; every item stands in the joined text (double quotes doubled).
- kind 2: no more items than commas plus `=`; no more errors, named sections and keys together than lines.

Changes, all kind 3. Each also checks that the old errors stay and move by the lines added before them:
- `spelling`: broken lines, comments, blank lines, spaces, case of keys, empty items, quotes around items, `+=` without
  items, a key set or removed right before it is set, items moved to a `+=` line right after. Sections stay the same.
- `error lines`: added lines that break a rule are listed as errors and have no other effect.
- `new keys`: keys that are nowhere in the file are added with known items, at the top, right after a header or anywhere.
  Nothing else changes.
- `lines at the end`: a header (used before, or new) and one line with `=`, `+=` or `=` without items, for up to 4 sections.
  Only the stated effect on that key.
- `headers in front`: the file's section names as bare headers before its first header. Sections then follow that order.

Points for the reviewer:
- One changed input holds several edits of the same kind, so that few inputs show more.
- `compare` learns what was changed from JSON in the name of the change.
- `new keys` and `error lines` compare with items and line numbers known from what was added, not read from the input.
- `check` joins the broken lines, only to see whether names, keys and items occur in the file.

## What no allowed property could catch

Nothing in set A. In general, an error wrongly reported or missed on a line of the generated input itself is seen only if
the same mistake shows on an added line or differs between two spellings.

## Deviations and other checks

- No deviations. No wrong solutions were written, and set A ran only in the round.
- `scratch/soup.py` ran the two right solutions on 30,000 random character mixes and 11 extreme inputs (up to 20,000
  characters): no property rejected them, and every changed input was allowed.
- I read `check.py` (the brief lists it); nothing of it is imported or copied.
- I opened nothing outside this folder. The session that started me put the repository's CLAUDE.md files in my context:
  general rules of the experiment, no bugs or truth inputs.
