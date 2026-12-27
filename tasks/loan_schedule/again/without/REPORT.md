# loan_schedule

Rounds used: 1 of 3. Rereading the spec against both files after it found nothing to change.
Right solutions pass on 40 of 40 seeds at every size. A script in `scratch/` also held the properties against the two right
solutions on 5000 inputs of my generator and 15000 broader allowed ones (extreme dates, ten holidays in a row, 1 to 60
payments), with all their changes: no rejection, no input that isn't allowed.

## Properties on one output (`check`)

- Kind 1: shape, keys, integer amounts from 0, 1 to `count` payments.
- Kind 1: payment dates are working days in the month of the due date.
- Kind 1, bound: not further from the due date than a row of closed days can be; before it only if the month has no working
  day left.
- Kind 2: principal lent = repaid + extra payments used + balance, at every payment.
- Kind 1: the first balance of 0 ends the schedule.
- Kind 1: the regular part is the same in all payments but the last; `count` of them are not more than the loan.
- Kind 1, bound: extra payments used so far are not more than those made so far. Kind 2: all are used if something is still
  owed at the last payment.
- Kind 1, bounds: the interest fits a 30-day month, less at most 2 days (looser in the first period), with a cent to spare.

## Properties on a change (all kind 3)

Each generated input gets `extra` if it fits, and two of the others.

- `extra`: one more extra payment. Earlier payments stay, the next one uses it (capped), interest is untouched if it falls on
  the payment date and follows the balance if earlier, the regular part stays.
- `scale`: amounts and rate multiplied. Interest scales, which shows the rounding to the nearest cent and half to even.
- `start`: another start changes only the first interest, by the days moved (30-day months, month ends count as 30).
- `due`: first_due moved by a day. Repayments stay, the first interest moves by the days, the 30th and 31st count the same later,
  a later due date is never paid earlier.
- `holiday`: a due date becomes a holiday. Only that payment moves, to the next working day or back, and no interest changes.
- `every`: another number of months. Payments of the same month keep their date.
- `start` and `scale` also get edits without effect: new order, an extra payment split in two, a holiday on a weekend, an extra
  payment after the end.

## What no allowed property could catch, or only in part

- A regular part that is constant but too small: any lower bound that is tight enough would pin it.
- A wrong day count that stays within 2 days below 30 per month, in periods after the first, such as the last day of February
  as the end of a period counting as 30 where the right count is 28. The first period shows it through `due`.
- Interest wrong by at most a cent through rounding, when neither the rate nor the amounts can be scaled within the limits.

## For the reviewer

The nearest to the line are the two date bounds, the `holiday` rule and the capped amount in `extra`. The
helper `_due` works out due dates, which are not an output field; no payment date, balance or interest is worked out.

## Deviations

None. No wrong solutions were written or run. `check.py` was not opened. I saw nothing outside this folder.
