# loan_schedule: done after 2 of 3 rounds
At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders; both right solutions pass on all 40.

## Seeds (of 40) on which a bug still gets past, round 2

| bug | targeted, 20 | hardened, 20 | both, 200 |
|---|---|---|---|
| end_of_schedule | 0 | 0 | 0 |
| extra_too_large | 2 | 2 | 0 |
| extras_on_the_day | 1 | 2 | 0 |
| interest_rounding | 1 | 11 | 0 |
| last_payment | 6 | 6 | 0 |
| short_month | 6 | 6 | 0 |
| working_days | 0 | 0 | 0 |

Round 1: short_month still got past the hardened grader on 4 seeds at 200 inputs. For round 2 I sharpened the lower bound on
the payment date and shifted the mix of inputs and of added extra payments. `interest_rounding` still passes the hardened
grader on 3 seeds at 50 inputs.

## Properties

On one output (`check`):
- Kind 1: shape, integers >= 0, 1 to `count` payments; working day; in the month of the due date; not before the due date if a
  working day is left in the month; balance 0 at the last payment and only there; the regular part is the same in all but the last.
- Kind 1, upper bounds: interest; extra used so far; principal part of every payment but number `count`.
- Kind 2: balance before = extra + principal part + balance after.

On a changed input (`changes`, `compare`), all kind 3, up to 3 per input:
- same: lists reordered, an extra split in two, an extra after the end, a weekend holiday. No effect.
- rate: multiplied. Only the interest changes, in proportion; if the higher rate gives whole cents, the lower one is that part
  of it, rounded half to even.
- extra: one added. Earlier payments and all dates stay; it is added up to what is owed; on the payment date it leaves that interest
  alone; otherwise the interest follows the balance.
- holiday: added. Payments on it move to the next working day (or back); amounts stay if no extra is dated in between.
- start: whole months, 1 day or 31st to 30th earlier. The first interest grows by 30 per month, 1, 2 or 0 days' worth.
- first_due: one month later. The first interest grows by 30 days' worth.
- rest: the loan taken up again at a due date gives the same remaining payments.

## For the reviewer: closest to the line

- The lower bound on the payment date works out the due date and looks for a working day. It is one-sided: a date that is too late
  passes it.
- "rate" with whole cents fixes the lower interest from the higher one. That is a relation between two outputs; neither is known.
- "extra" fixes `extra` of one payment, and "holiday" the new date, from the other output. The spec states both effects.
- At rate 0, or with tiny amounts, the upper bound on the interest leaves only 0 (and "at least 0" is the other side).
- `changes` works out due dates and likely payment dates, only to place extras and holidays.

## What no allowed property could catch

Nothing in set A. Weak spots I know of: a payment that is always too late in its month is seen only through "holiday" and "rest";
exact halves need a rate low enough to be multiplied to whole cents (at most 3000), so ties at high rates are left to the targeted
grader; "first_due" and "rest" need inputs without early extras.

## Checks and deviations
- `scratch/stress.py`: day_by_day_payments, a right solution, on 40000 wide-ranging allowed inputs and 20000 targeted ones with their
  changes: no rejection and no disallowed input. Its first run found an added extra over the allowed amount, fixed before round 1.
- Set A was read, and run only in the two rounds. No wrong solutions were written or run.
- No deviations from the brief. I opened nothing outside this folder. The project's CLAUDE.md files were in my context from the
  start, without my opening them; they describe the study in general but show no solutions, inputs or results.
