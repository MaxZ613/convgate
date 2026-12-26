# shift_pay: report

Rounds used: 1 of 3. Rereading the spec against both files found nothing more to change. Both right solutions pass at every
size on all 40 seeds, for both graders. There are no made-up bugs in this folder, so nothing here measures how many mistakes
the graders catch.

## Targeted inputs
1 to 3 employees (5% of inputs: 10 to 20), about 11 shifts. Starts, ends and breaks sit on or next to 06:00, 22:00, midnight
and the week's edge; shift lengths at `break_after` and one more; limits equal to, one off or inside a worked week's
total; holidays on or next to worked days; offsets with minutes and both signs; ids that test the order; rates and
percentages that often give exact half cents. In 1,000 inputs: overtime in 86%, a half cent in 42%, a shift across the
week's edge in 58%, a shift only partly on a holiday in 64%.

## Properties
`check`
- Kind 1: shape, keys, whole numbers, `week` is a Sunday, known employee, order without repeats.
- Kind 1: at least 1 paid minute, overtime within paid, no overtime before `weekly_limit` paid minutes.
- Kind 1: no more paid minutes than clocked in that week; pay between plain rate and rate plus the highest percentage.
- Kind 2: per employee, paid minutes = clocked minutes, less at most one `break_minutes` per shift.

`changes` / `compare`, all kind 3 (each input gets the first two and up to two of the others)
- rewritten: new order, offset and UTC moved together, whole weeks moved, breaks cut off, shifts split, unworked holidays added.
- minutes added: one-minute shifts after an employee's other work of the week, and for a new employee, often at edges.
- rates: exact pay is proportional to the rate, rounded once, half up.
- limit: overtime moves with the limit; at limit 0 all minutes off holidays are overtime.
- kept: shifts removed; weeks of an employee that keep their shifts keep their entry.
- holiday work: daytime shifts on a holiday add paid minutes and `holiday_percent` pay, no overtime.
- all holidays: every worked day made a holiday; no overtime, same paid minutes, holiday (or higher night) pay.

## For the reviewer to judge
- The pay bounds meet when all three percentages are 0, and the kind 2 total is exact when `break_minutes` is 0.
- "minutes added", "all holidays" and "limit" at 0 state the changed entry's pay or minutes fully, as the effect of the change.
- "rewritten" cuts the break off in the changed input; it says only that the answer stays the same.

## What no allowed property catches for certain
- The full pay of an entry is never worked out. A mistake that needs a particular mix within one shift is seen only if a
  change disturbs that mix.
- After a minute is added to an entry with rounded pay, amounts are compared to within a cent, so errors below that are
  missed there. "rates" compares exactly.
- State kept between calls, time and memory are not aimed at.

## Deviations
- A full round took about 2 minutes, not 1. Making the inputs and changes takes about 1 ms per input; the rest is the tool
  running the solutions.
- Before the round, scratch/stress.py ran only the right solutions, on wide and extreme allowed inputs too. It also ran the
  reference in check.py on them. No failure.

Nothing outside this folder was opened, listed or searched, apart from running the Python named in the brief.
