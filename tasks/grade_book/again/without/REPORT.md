# grade_book

Rounds used: 1 of 3. The right solutions pass on 40 of 40 seeds at every size, with both graders. A last reading of the
spec against both files found nothing more to change. No file was changed after the round.

## Properties on one output (`check`), all kind 1
- Shape: keys, order of students and categories, whole numbers from 0 to 1000 or null.
- Total and grade are both null or neither. A student with a result has a total.
- The total lies between the lowest and the highest result. The grade is a listed one and its `from` is not above the total.
- `dropped`: only regular marks of that category that count for the student, no repeats, in the order of `assignments`, at
  most `drop`, at least one regular mark kept, and a result where something is dropped.

## Changes (`changes` and `compare`)
- `same`: a chain of steps that leave results, totals and grades as they are. Each step has its own function and comment, so
  one can be struck without the others.
  - kind 3: shift all dates; rewrite excused entries; move on-time work earlier; add or remove 0-point entries for overdue
    work; scale weights; scale points and `max` of a category; replace a late mark by an on-time one with the deduction taken,
    or halve `late_percent` and double the days; share a category's weight with an exact copy; add a category without regular
    marks; add assignments that are left out; reorder; add a mark that is lowest in its category and raise `drop` by one.
  - kind 2: move points from a regular mark to a bonus mark where nothing is dropped.
- `halves`, kind 3: cut a category into two with equal `max` sums and half of the weight each; the total stays.
- `mirror`, kind 2: swap points and missing points; the two results, and the two totals, add up to 100 percent.
- `minimum`, kind 3: take every `minimum` away (or set all to 100); the grade moves one step per result below it.
- `full`, kind 3: bonus marks worth all of `max` lift every result to 100 percent, and the grade to the best.

Each generated input gives 3 or 4 changes, so 5 inputs hold one generated input, and 20 hold four or five.

Most likely to be questioned: `_take_deductions` works out the deduction of a mark (an input value, not an output field) to
build the changed input. `_spread_lateness` covers part of the same rule without doing so.

## What no allowed property here catches
The targeted inputs do contain these cases, so the targeted grader can see them.
- An exact half that is rounded to even instead of up: 1000 and 1001 are both accepted by `mirror`, since telling which is
  right needs the exact value. Always rounding up instead of to the nearest is missed for the same reason.
- The grade taken from the rounded total, or a rounded result compared with `minimum`, when the exact value is just below the
  limit. The output shows only the rounded value, so `minimum` accepts both there.
- A grade that is too low when the total equals a `from` below 100 exactly, or a result equal to a `minimum` below 100 that
  lowers the grade. The same mistake at exactly 100 percent is covered by `full`.

These are from reasoning; no wrong solution was written or run, and the folder holds none.

## Deviations
- A throwaway script, `scratch/look.py`, ran the right solutions on 3000 extreme allowed inputs (first and last allowed dates,
  40 assignments, 6 categories, empty lists). It also used `check.py` to count how often my inputs reach equal limits,
  drops and nulls. Neither of the two files imports or copies `check.py` or a solution.
- One early command, with a wildcard in its `cd`, was refused by the guard; I listed the files and used full paths instead.

Nothing outside this folder was opened, listed or searched, apart from running the Python named in the brief. The project's
general instructions (CLAUDE.md) were in my context from the start.
