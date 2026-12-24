# Report s2b-a: the tasks `invoice_run` and `loan_schedule`

## For the user

- Two longer tasks are ready: one turns draft invoices into final amounts, the other works out the payments of a loan.
  Each spec is a page with about ten rules, several of them against habit.
- Two separately written reference solutions agree on all 3,000 truth inputs of each task.
- A fresh reader got each spec and nothing else, and wrote a solution. **Both solutions were right on all 3,000 inputs.**
  So the specs are clear. It is also a first sign that these tasks may not be hard enough for a strong model.
- That is one attempt per task by a strong model, so it says little about how often the pilot models slip.
- No paid API calls or downloads, and nothing is committed.

## Files

`tasks/invoice_run/`, `tasks/loan_schedule/`, `tests/test_invoice_run.py`, `tests/test_loan_schedule.py`. Nothing shared was
changed. The specs are 90 and 98 lines.

## Results

Tests: 36 passed in 19 s (both task files and `tests/test_tasks.py`). The other test files were not run.
`python -m convgate <task>` takes about 4 s per task. Each right solution is right on truth and passes both graders.

How many of the 3,000 truth inputs each rule decides, with that rule broken in a copy of `check.py`. The specs hold about
ten rules each; some have parts, and each part is broken on its own.

| `invoice_run` | inputs | `loan_schedule` | inputs |
|---|---|---|---|
| tier's upper bound included | 860 | due dates from the first, not the last clamped | 611 |
| volume summed per product, not per line | 1012 | weekends move the payment | 2190 |
| credit lines left out of the volume | 557 | holidays move the payment | 1013 |
| credit lines get no tier | 1721 | backwards if in another month | 1532 |
| customer discount on what is left | 1756 | interest between due dates, not payment dates | 2094 |
| customer discount also on credit lines | 1623 | a period from a month's end starts on day 30 | 707 |
| discounts round half to even | 793 | an end on the 31st becomes 30 only after a 30 | 302 |
| each discount rounded on its own | 1084 | months of 30 days | 2459 |
| top-up before tax, so taxed | 1072 | interest rounds half to even | 158 |
| no top-up for pure credit invoices | 1072 | principal part rounded down | 998 |
| tax on the sum per class, not per line | 1006 | principal part stays the same after extras | 1674 |
| tax rounds half away from zero | 650 | last payment takes the rest | 809 |
| newest first | 1603 | earlier extras lower this interest | 1088 |
| same day keeps input order | 859 | same-day extras come after the interest | 776 |
| customers in input order | 826 | extras go by payment date, not due date | 804 |
| | | the schedule ends when the balance is 0 | 456 |

The two 1072s are a coincidence: 420 inputs are in both.

Pairs that affect each other: inputs where, with both rules broken, other output fields are wrong than those wrong with
either one broken. So one slip hides or causes the other.

| Pair | Inputs |
|---|---|
| tier bound / credits left out of the volume | 226 |
| tier bound / volume per product | 340 |
| discount on the rest / discounts half to even | 76 |
| taxed top-up / no top-up for pure credits | 612 |
| tax per class sum / tax half away from zero | 572 |
| due dates from the first / month end counts as 30 | 390 |
| backwards in the month / interest between due dates | 565 |
| extras by payment date / backwards in the month | 376 |
| part rounded down / last payment takes the rest | 446 |

## Cold readers (one fresh subagent per task, spec only)

Neither got anything wrong: 0 of 3,000 truth inputs each, and both graders pass. Neither found a sentence that could change
an answer. What they paused on:

| Sentence | Outcome |
|---|---|
| "Only the last tier has `up_to` null": could the last tier have a bound? | Spec's fault, though outside the allowed inputs as meant. Now "always has", "and no other tier has" |
| Discount on "what is left": before or after rounding? | Not changed: the Rounding section settles it |
| Is the top-up the full difference when the subtotal is negative? | Not changed: "equal to the difference" |
| "`d1` is now 30": also if it was 30 from the start? | Not changed: it describes the value |
| A payment moved backwards can fall on or before `start` | Not changed: the rule has no exception, and all three solutions agree |
| Interest for the whole period although an extra payment came inside it | Not changed: stated in so many words |

The readers saw the specs before two small edits: the tier sentence above, and a line break in the loan spec.

## Decisions

- **Order:** both specs, then both random generators, then the rest. The generators were not changed afterwards. I had read
  the brief, so "from the spec alone" holds for the order, not for what I knew.
- **Invoices, added beyond the brief's bullets:** the volume is summed per product over the invoice. The top-up belongs to
  a tax class named in the input. The customer's discount comes after the tier's, not added to it.
- **Loans:** the principal part is fixed, so the interest comes on top. A fixed total payment would need rules for interest
  larger than the payment. Extras dated before the payment date lower that payment's whole interest; those on the date don't.
- **Every answer is unique,** so each check compares exactly, types included.
- **The pair measure was changed twice** while building. Whole answers hid effects, because a wrong date shows anyway.
  "Shows only with the other kept" missed slips that cancel. The table uses the final one, for all pairs.
- **Two loan pairs were dropped from the test.** Month end as 30 / 31 to 30 gives a wrong interest either way, only by
  another amount (1 input under the second measure; not counted under the final one). Backwards in the month / same-day
  extras reached 56 inputs even after I aimed truth inputs at it, below the floor of 60 that I set for pairs myself.
- **Truth inputs were extended** with due dates clamped by February and extras around a payment moved backwards.

## For whoever decides which tasks to keep

The same broken copies, on the 3 examples and the 200 random inputs. The random inputs never notice "customers in input
order" or "extras go by payment date", and at most 5 of 200 notice half away from zero for tax, half to even for interest,
same-day extras, 31 to 30, and clamping. The examples notice 7 of the 15 invoice parts and 8 of the 16 loan parts.

## Deviations

- **A folder listing showed attempt file names.** While looking at `tasks/daily_z/` I ran a recursive `ls` that also printed
  names under `attempts/` (`01.py`, `01.json` and so on, and the two model folders). I opened none of them.
- The global rule to log to `pipeline.log` was not followed, since this job allows nothing outside the worktree.

## Open questions

1. Both cold readers were right on everything. Is that hard enough for the round, or should the older model be ready?

## Blocked

Nothing.
