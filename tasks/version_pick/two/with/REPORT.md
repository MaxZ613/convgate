# version_pick: report

**Rounds used: 2 of 3. Done:** at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right
solutions pass on all 40. Nothing in the two files was changed after round 2.

## Bugs that still get past (seeds of 40, round 2)

| Bug | targeted, 20 | hardened, 20 | either, 200 |
|---|---|---|---|
| below_with_a_stage | 11 | 19 | 0 |
| unfinished_under_below | 7 | 8 | 0 |
| what_opens_unfinished_versions | 1 | 4 | 0 |
| parts_as_text | 2 | 2 | 0 |
| builds_of_equal_versions, length_of_the_wait, parts_not_written | 0 | 0 | 0 |

At 50 inputs the targeted grader lets none through; the hardened one lets through below_with_a_stage (5) and
unfinished_under_below (1). In round 1, at 200, the hardened grader let through 7 and 2 of these; the targeted one none.

## Properties

`check`, all kind 1: shape and types; every entry is a release as written; no repeats; order of `offered`; the pick is in
`offered`; the pick is not lower than `current` (one-sided bound).

`changes` and `compare`, all kind 3. Each input gets "no effect" and up to two of the others.

- **no effect:** dates moved to exactly `wait` or `wait` + 1 days on the same side, `fix` releases re-dated, `withdrawn` set
  freely on versions equal to `current`, releases added that one rule leaves out, limits added that all releases meet.
- **twins:** every release again with a higher build: both on offer or neither, and the pick moves to its copy.
- **one more limit:** only the releases that don't meet the added limit go; a pick still on offer stays the pick.
- **open a number:** an unfinished `from` limit plus an unfinished release beside a finished one of that number.
- **new line:** a release on offer is added in an unused line; the effect on the pick follows from lowest/highest line.
- **new fix:** a `fix` of today is added beside a release of the same number.
- **other current:** same offers; the pick stays if it takes part for both values.

All but "other current" are applied to a restated input: parts, counters and builds renamed in the same order, versions
written otherwise, days shifted, lists reordered (kind 3).

## For the reviewer

- "one more limit" uses `_meets`, which states the rule of the one added limit to say which releases go. It never decides from
  the input alone what is on offer. It is the closest to the line. If struck, below_with_a_stage and unfinished_under_below
  would be caught less often.
- "new line" and "new fix" name the new pick outright, as the effect of the added release relative to the old pick.

## What no allowed property could catch

No bug of set A. No property says from one input alone that a release is missing from `offered`, or that a `null` pick is
wrong; those show only through changes, so they need more inputs.

## Deviations and what I saw

- I ran a right solution (`correct/tuning/tuple_keys.py`) in `scratch/stress.py` on my inputs and on extreme ones (edge dates,
  100 releases, 10 limits): 4000 each, no rejection, no input that isn't allowed. No wrong solution was written, and set A ran only in rounds.
- Opened nothing outside this folder. The session itself showed me the repository's `CLAUDE.md`, which describes the
  experiment in general (sets A, B and C exist) but no solutions or truth inputs. The shell tool also saved one long output of
  mine, a print of files in this folder, outside it; I did not open that copy.
