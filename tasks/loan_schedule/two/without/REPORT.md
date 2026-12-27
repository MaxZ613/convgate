# loan_schedule

Rounds used: 1 of 3. I reread the spec against both files before it and found nothing more to change. The right solutions pass on 40 of 40 seeds
at every size, with both graders. There were no made-up bugs in the folder, so nothing here measures how much is caught.

## Properties

`check`
- Kind 1: 1 to `count` objects with the five keys; integers from 0; dates in the right form.
- Kind 1: each payment is on a working day and in the calendar month it is due.
- Kind 1: the balance is 0 after the last payment and only then.
- Kind 1: principal parts are at most principal / count (except payment `count`) and equal until the last one; the loan
  is shorter than `count` only if extras were used.
- Kind 1: by each payment date, no more extra money is used than was paid up to it (upper bound only).
- Kind 2: each balance is the one before it, less extra and principal.

`changes` / `compare`, all kind 3 (at most 4 per input)
- `add_extras`: added extra payments count at the first payment on or after their date; interest falls in proportion if
  dated before the payment, not if dated on it; dates and regular part stay.
- `later_loan`: the loan without its first k payments, as a loan of its own, goes on the same.
- `longer_steps`: with k times `every`, the dates are every k-th old date (used if `later_loan` doesn't fit).
- `close_days`: a new holiday moves only a payment on that day, to the next working day or, if the month has none, back;
  interest stays.
- `other_rate`: interest in proportion to the rate, within rounding; nothing else changes.
- `move_start`, `move_due`: known number of interest days more or less in the first period.
- `other_rate` and `move_start` also carry changes without effect: harmless holidays, an extra split in two, an extra
  after the end. Every changed input has its lists in a new order.

Closest to the line, for the reviewer: `move_start` and `move_due` fix the new interest to the cent when the old period
has 0 interest days (30th to 31st). `close_days` fixes the new date. Both rest on the exception for kind 3.

## What the properties can't or can only partly catch

- Half to even: seen only from a period of 0 days, so rarely on plain random inputs. Elsewhere a half can't be told from
  its neighbours without working out the interest.
- An error of at most a cent in single amounts of interest, if it is the same in the changed input.
- A regular part that is too low but the same in all payments, if the changed loans have it too: a lower bound next to the
  upper one would pin it.
- An extra payment in the input itself that is used too late: only the added ones are followed.

## Deviations

None from the brief. `scratch/` holds two scripts that try the properties on 300 other seeds and count how often the inputs
hit month ends, halves and so on; they use the reference answer in `check.py`, the two files don't. No wrong solutions were
written or run.

Outside this folder: nothing opened or seen, apart from running the Python named in the brief. The project's CLAUDE.md was
in my context from the start; it names set A, B and C and the truth folder but shows nothing of them.
