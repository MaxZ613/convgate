# Loan schedule

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

The schedule lists the payments that pay back a loan: when each one is taken, and how much of it is interest.

## Input

    {"principal": int, "rate": int, "start": "YYYY-MM-DD", "first_due": "YYYY-MM-DD",
     "every": int, "count": int, "holidays": ["YYYY-MM-DD", ...],
     "extras": [{"date": "YYYY-MM-DD", "amount": int}, ...]}

- `principal` is the amount lent, paid out on `start`. All money is in whole cents.
- `rate` is the interest rate for a year in basis points: 10000 is 100 %.
- `first_due` is the due date of the first payment. It is later than `start`.
- `every` is the number of months between payments, and `count` is the agreed number of payments.
- `holidays` is in no particular order and may be empty. It has no repeats, and a holiday may fall on a weekend.
- `extras` are extra payments made by the borrower. The list is in no particular order and may be empty, and several may
  have the same date. Every extra payment is dated later than `start`.
- Sizes: `principal` from 10000 to 1000000000, `rate` from 0 to 3000, `every` from 1 to 12, `count` from 1 to 60, at most 10
  holidays and at most 20 extra payments, each with an `amount` from 1 to 1000000000. All dates are real calendar dates in
  the years 2000 to 2099, and so are all due dates that follow from the input.

## Dates

### Due dates

Payment number `n` is due `(n - 1) * every` months after `first_due`, on the same day of the month as `first_due`. If that
month is too short to have this day, the payment is due on the last day of that month.

### Payment dates

Saturdays, Sundays and the dates in `holidays` are not working days. A payment is taken on its payment date, which is its
due date if that is a working day, and otherwise the next working day after it. If the next working day is in another
calendar month than the due date, the payment date is the last working day before the due date instead.

## Interest

### Interest days

The interest of a payment covers the period from the due date before it to its own due date. The period of the first
payment runs from `start` to `first_due`.

The number of interest days counts every month as 30 days. For a period from date 1 (year `y1`, month `m1`, day `d1`) to
date 2 (`y2`, `m2`, `d2`):

1. If date 1 is the last day of its month, February included, set `d1` to 30.
2. If `d2` is 31 and `d1` is now 30, set `d2` to 30. In all other cases `d2` stays as it is.
3. The number of days is `360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)`.

### Amount

    interest = balance * rate / 10000 * days / 360

It is worked out exactly and rounded once, to the nearest cent. An exact half goes to the even cent. `balance` is what is
still owed when the interest is worked out, as described under "Order of events". Interest is never added to the balance.

## Principal

The regular principal part is `principal / count`, rounded down to a whole cent. It is the same for the whole loan.
Each payment repays the regular principal part, or the whole remaining balance if that is smaller.

Payment number `count` repays the whole remaining balance, whatever its size.

## Order of events

The balance starts at `principal`. For each payment in turn:

1. Extra payments dated after the previous payment date and before this payment date are taken off the balance. For the
   first payment, these are all extra payments dated before its payment date.
2. The interest is worked out on the balance that is left, for the whole period.
3. Extra payments dated on this payment date are taken off the balance.
4. The principal part is taken off the balance.

An extra payment never takes the balance below 0: only as much of it is used as is still owed, and the rest is ignored. Extra
payments dated after the last payment date are ignored.

The schedule ends with the first payment after which the balance is 0. Payments that would come later are not made and not
listed.

## Output

A list with one object per payment, in order:

    {"date": "YYYY-MM-DD", "extra": int, "interest": int, "principal": int, "balance": int}

- `date` is the payment date.
- `extra` is the sum of the extra payments used in steps 1 and 3 for this payment.
- `interest` is the interest of this payment.
- `principal` is the principal part of this payment. It is 0 if extra payments had already brought the balance to 0; the
  payment is listed all the same.
- `balance` is what is still owed after step 4.

All amounts are integers (`1`, not `1.0`).
