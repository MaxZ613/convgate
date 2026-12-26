# grade_book: report

Rounds used: 2 of 3. The tool counts it as done: at 200 inputs every set A bug passes on 0 of 40 seeds for both graders, and both
right solutions pass on 40 of 40. Neither file was changed after round 2.

## Bugs that still get past (seeds of 40, round 2)
| Bug | targeted, 20 | hardened, 20 | targeted, 200 | hardened, 200 |
|---|---|---|---|---|
| bonus_use | 0 | 0 | 0 | 0 |
| category_average | 0 | 1 | 0 | 0 |
| half_tenth | 9 | 24 | 0 | 0 |
| late_base | 0 | 8 | 0 | 0 |
| minimum_steps | 8 | 18 | 0 | 0 |
| missing_work | 4 | 5 | 0 | 0 |
| result_limit | 1 | 1 | 0 | 0 |

At 50, only half_tenth (11) and minimum_steps (8) pass the hardened grader. Round 1 had left half_tenth at 5 of 40 at 200 (hardened).

## Properties
No property is of kind 2. Kind 1, in `check`: keys, types, order of students and categories; result from 0 to 1000; dropped ids are regular, of the category, in
order, at most `drop`, never all, never a left-out assignment; no result without regular assignments, and a result if there is a
regular mark; no total or grade exactly when no result; total between lowest and highest result; `from` of the grade not above the total.

Kind 3, in `changes` and `compare` (up to 5 of these per input, in random order):
- rearranged: order of marks, students, categories; ids; shift of dates; factor in the weights
- marks restated: content of excused entries, missing work as 0 or as excused, day of work in time, a left-out assignment added
- lateness traded: a late mark against a mark in time with the points left after the deduction
- category without regular marks added: no effect
- points divided: points, late_percent, minimums and limits by one number
- marks mirrored: p becomes max - p, so results and totals add up to 1000 or 1001, and limits are mirrored
- bonus added: rise of result and total
- drop raised: one more mark dropped, nothing gets worse
- assignment resized, twin added: order of dropping by share, then higher `max`, then place
- minimum moved: grade moves one step or not at all

## For the reviewer: the closest calls
- "lateness traded" applies the deduction rule to the input to make an equal mark. It never works out an output field.
- "bonus added" uses the sum of `max` of the kept marks (from the output's own `dropped`) and the weights to state the rise.
- "drop raised", "bonus added" and "twin added" use which assignments are left out for a student (`_counted`).
- "minimum moved" reads from the reported result whether it is below the minimum, and allows both when rounding hides it.
- "marks mirrored" is a consequence of the result formula, not a sentence of the spec.

## What no allowed property could catch
No set A bug is in this group. From thinking only, not tested: the total as a weighted average of the results is not checked directly,
as that would work it out; it is only tested through bounds and changes. A comparison of a rounded total or result with a limit shows
only if the points can be divided, so it needs inputs where they share a factor.

## Deviations
- `scratch/stats.py` imports `check.py` to count how often my inputs reach edges of the spec (exact halves, ties, limits). The two
  files themselves import nothing from the task.
- No wrong solution was written, and set A was run only in the two rounds.
- `--right` was run 5 times; one of these stopped on an error in my generator.

## Outside this folder
I opened nothing outside it. One command's output was too long, so the harness saved it to its own folder and showed me a preview; I
did not open that file. The session also gave me the repository's CLAUDE.md, with the study's general rules, without my asking.
