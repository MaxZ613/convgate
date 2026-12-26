# room_bookings: report

**Rounds used: 2 of 3.** After round 2 every bug of set A passes on 0 of 40 seeds at 200 inputs for both graders, and both right
solutions pass on 40 of 40. The files were not changed after it.

Seeds (of 40) on which a bug still gets past, round 2:

| bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| claim_order | 3 | 0 | 3 | 0 |
| past_midnight | 1 | 0 | 1 | 0 |
| stop_after_move | 1 | 0 | 1 | 0 |
| skip_against_move, stop_day, stray_move, week_anchor | 0 | 0 | 0 | 0 |

At 5 inputs the graders are much weaker: claim_order 18 / 21, past_midnight 19 / 20, stop_after_move 14 / 20, stop_day 6 / 6,
week_anchor 1 / 3 (targeted / hardened).

Round 1 also had 0 for every bug at 200, but both right solutions failed on 7 seeds there, because the outputs went over the tool's
limit of 20,000,000 bytes per run. I shortened the periods and aimed more moves at other bookings. Outputs now average about 2 kB.

## Properties

Kind 1, in `check`:
- shape, keys and types; `blocked_by` is null exactly when granted; known series; the room of the series
- day in the period and not closed; order by date, start and room; at most `times` entries per series
- each entry is at a move's target, or at the usual start on a day not excluded by `first`, `stop`, `skip`, weekday or day of month
- equal entries are not in an impossible order of consideration
- no two granted bookings of a room clash
- the series named by a refused entry has a granted, clashing booking that can have been considered before it

Kind 3, change "same bookings" (one input, all rewritings at once; the answer is the same up to names and a shift of `start`):
- `first` earlier, with the gained dates skipped and `times` raised by their number; `stop` replaced by skips
- moves and skips added for days that are not dates; moves added for skipped dates
- minutes moved between `gap` and `minutes`; all times of day shifted; priorities, ids and rooms renamed in a way that keeps
  their meaning; lists in a new order

Kind 3, change "series added" (all bookings moved, considered last):
- the other entries stay exactly as they are; the added entries are those its moves say
- an added booking that clashes with one granted before it is refused and names the earliest one

No property of kind 2 is used.

## For the reviewer: closest to the line
- "can have been considered before it" and "a day not excluded by" compare against the rules, but in one direction only.
- The rules for the added series fix its entries and `blocked_by`. I rely on the exception for kind 3 there.

## What the properties can't catch
Every bug of set A is caught. By reasoning, not tested: a solution that drops an unmoved booking in the same way in both
outputs, or names the wrong one of several blockers only for bookings outside the added series, can get past the hardened grader.
No property says that a given unmoved date must be listed, since that would be working out the answer.

## Deviations
- `scratch/fuzz.py` calls `reference` in `check.py` to count rows, refusals and output bytes of my inputs. It is not used in the two files.
- The same script ran the two right solutions on extreme allowed inputs (8 streams of 400): no rejection, no input that isn't allowed.
- Round 1 was started although `--right` had just failed, because I chained the two commands.

## Outside this folder
I opened nothing outside it. My session was started with the project's and the user's CLAUDE.md already in view. The project's names
sets B and C and the truth inputs, but shows none of their content. One long tool output was saved by the harness outside this folder;
I did not open it, and read the files again here instead.
