# Report: library_loans

Rounds used: 1 of 3. The tool had no made-up bugs in this folder, so the round only showed that both right solutions pass
(40 of 40 seeds at 5, 20, 50 and 200 inputs, both graders). A rereading of the spec before the round found nothing more to
change. My own script also ran one right solution on 1500 targeted and 1500 plain random inputs with their changes: all
inputs allowed, no property failed.

## Properties of one output (`check`)

- Kind 1: shape and types; the due date is an open day and not before the last day of the loan period; renewals between 0 and
  the smaller of `max_renewals` and the number of requests; overdue is 0 or more than `grace`; overdue is at most the calendar
  days from due date to return or today; with grace 0, at least 1 if returned after the due date (or still out and today open).
- Kind 1: `suspended` has no repeats, is in order, and names only members who returned something and have overdue days in the
  output; a suspension ends no earlier than return + overdue days for each item.
- Kind 2: a member's `until` is at least the first late return + the sum of the member's overdue days.

## Changes (all kind 3; four per input where they fit: the first three and one of the others)

- One more request per loan, after those it has: refused, nothing changes; granted, one more renewal, the stated due date, and
  fewer overdue days by the open days passed.
- More loans, copies returned last by their member: other entries stay; same due date and renewals; overdue differs by the open
  days between the two ends; one more suspension after the last one.
- One day opened or closed (a last day of a period, or a day of return): due dates on it move, others stay; overdue differs
  by that day.
- Same answer: loans reversed, lists shuffled, dates shifted with weekdays, reservations and requests without effect, return
  moved within a closed run, redundant dates, an unused kind.
- Other grace: overdue stays or is forgiven as a whole.
- Later today: only items still out change, by the open days added.
- In all of them, a member for whom nothing changed keeps the same `until`.

## Closest to the line, for the reviewer

- The two bounds on overdue days with grace 0 fix the value 1 for an item returned the day after its due date.
- The names in `suspended` and the total together fix which members are listed, given the overdue days in the output.
- The added request and the added loan state the whole effect exactly, using the parent's output.

## What no allowed property catches

- If a loan reports 0 overdue days with grace above 0, the forgiven number is unknown, so after a change only a bound holds.
  Such mistakes show only through the change to a smaller grace, and there only as a bound.
- A wrong due date or renewal count after requests in the middle of a list isn't checked directly, only through the last
  request, the edits without effect, and the opened or closed day. A mistake consistent under all of these would pass.
- State kept between calls isn't aimed at.

## Deviations

None. No wrong solutions were written or run. Scratch scripts are in `scratch/`. The generator works out due dates with its own
small helper, only to choose days near them.

Seen outside this folder: nothing was opened, listed or searched. The project's CLAUDE.md files were in my starting context
(general rules of the experiment, nothing about this task's wrong solutions).
