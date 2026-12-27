# loan_schedule

**Rounds used: 1 of 3.** At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right solutions
pass on 40 of 40 at every size.

## Bugs that still get past (seeds of 40)

| Bug | targeted, 20 | hardened, 20 | targeted, 200 | hardened, 200 |
|---|---|---|---|---|
| end_of_schedule | 0 | 0 | 0 | 0 |
| extra_too_large | 5 | 5 | 0 | 0 |
| extras_on_the_day | 0 | 2 | 0 | 0 |
| interest_rounding | 0 | 3 | 0 | 0 |
| last_payment | 27 | 27 | 0 | 0 |
| short_month | 17 | 17 | 0 | 0 |
| working_days | 1 | 1 | 0 | 0 |

At 50 inputs, last_payment still passes on 16 seeds and short_month on 3 for both graders, interest_rounding on 1 for the
hardened one. The generator is thin on principals that `count` doesn't divide, combined with few or no extra payments.

## Properties

`check`
- 1: list of 1 to `count` objects, right keys, whole amounts from 0, date format.
- 1: payment on a working day, in the month it is due; not before the agreed day of the month if a working day is left there.
- 2: owed before = extra + principal + balance. 1: the balance is 0 after the last payment and only then.
- 1: equal principal parts before the last payment; a larger last one only at payment `count`; part * count <= principal.
- 1: extras used so far <= extras made so far. 2: up to the last payment but one, their totals are equal.
- 1: loose bounds on later interests (30 * every, plus or minus 5 days); no interest at rate 0.

`changes` and `compare`, all kind 3
- same: new order, a split extra, a weekend holiday, an extra after the end: the same answer.
- scale: money and rate scaled; interest scales up to rounding. If the scaled interest is whole, the other is it divided by
  the scale, rounded half to even.
- extra: one more extra payment: used at the right payment, interest unchanged if on the payment date, else in proportion.
- start a month earlier: 30 more interest days in the first period, nothing else.
- holiday: moves only a payment taken that day, backwards only if the month has no working day left; amounts stay.
- without the first payments: the rest of the loan is a loan of its own with the same payments.
- every: same dates at the same number of months, interest in proportion to the months (some February periods left out).
- first_due a day earlier: one interest day less in the first period (0 or 1 from a 31st), later interests the same.

## For the reviewer: closest to the line

- "too early in the month" (kind 1) bounds the date on one side only; it says nothing about dates that are too late.
- "scale" with a whole scaled interest fixes the first interest from the second output, not from the input.
- `_due` works out due dates, to place changes and for the months of payments. It is not compared with a date in the output.

## What no allowed property here catches

- No bug of set A is left. Not covered directly: a payment moved past the next working day to a later one in the same month,
  and the interest days of periods that end in February, other than the first period. The loose bounds and the other
  changes see these only in part.

## Checks and deviations

- The right solutions agreed with each other and passed every property on 33,000 other inputs (25,000 over the whole
  allowed range), and on 8,000 more after a last change to the mix of changes, before round 1. Script: `scratch/stress.py`.
- Outside this folder: only the output file of my own stress run, which the harness put in its temp folder when the run went
  to the background. Nothing else was opened, listed or searched.
