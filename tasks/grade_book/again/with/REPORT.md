# grade_book: report

Rounds used: 1 of 3. Every bug of set A was caught on all 40 seeds at 200 inputs by both graders, and both right solutions passed
on all 40, so the round 1 files count.

## Bugs that still get past (of 40 seeds)

| Bug | targeted, 20 | hardened, 20 | either, 200 |
|---|---|---|---|
| half_tenth | 2 | 13 | 0 |
| minimum_steps | 5 | 15 | 0 |
| late_base | 0 | 7 | 0 |
| bonus_use, category_average, missing_work, result_limit | 0 | 0 | 0 |

At 50 inputs the hardened grader still lets through half_tenth 4, minimum_steps 2 and late_base 1; the targeted one none.

## Properties

Facts about one output (`check`), all kind 1:
- shape, keys, types, order, results and totals from 0 to 1000, listed grades
- `dropped`: regular, not excused, in order, no repeats, at most `drop`, one regular mark kept
- total between the lowest and highest result; total and grade null together
- the `from` of the grade is not above the total
- with one result whose `minimum` is also a grade limit, the next worse grade can't come out
- without minimums, a higher total has no worse grade

Changes, up to 4 of these 8 per generated input:
- the same marks written differently: nothing changes (3)
- excused from all but one category: the total is that category's result (3)
- a category cut into its assignments, weighted by `max`: the total is the old result (2 and 3)
- more bonus points: results rise by points over the `max` left, up to 100 percent (3)
- one more zero and one more drop: only the zero is dropped in addition (3)
- a larger scale for one assignment: if its mark was dropped, nothing changes (3)
- one more category, at 0 or 100 percent: the total moves by its weight, the grade the right way (3)
- no minimums: only the lowering of the grade goes away (3)

For the reviewer, the closest calls: "written differently" turns late work into work in time with the points after the
deduction; "more bonus points" uses the sum of `max` of the regular marks left, given the output's own `dropped`; "no minimums"
counts results below their minimum in the output; and "between the lowest and highest result" leaves one value when all results are equal.

## What no allowed property could catch

No bug of set A was out of reach. By reasoning only, not tested, these are weak spots of the hardened grader:
- which of several marks with equal shares above 0 is dropped (only ties at 0 are checked)
- a result shown equal to its minimum may be just below it; this is only settled for a student with a single result
- a total worked out from rounded results is seen mainly through the cut category

## Deviations

- The right solutions were also run in `scratch/fuzz.py`, on 1500 extreme and 1500 generated inputs with their changes. All
  held. No wrong solution was written, generated or run outside the round.

Seen outside this folder: nothing of the repository's files. The session's start-up context held the repository's `CLAUDE.md` (general
project rules, nothing about unseen solutions), which I did not open myself.
