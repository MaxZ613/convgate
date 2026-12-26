# cohort_retention: report

**Rounds used:** 1 of 3. The tool counts the task as done; nothing was changed after the round.

**Bugs that still get past:** at 20 and at 200 inputs none, for both graders (0 of 40 seeds each). Both right solutions pass on
all 40 seeds, and the properties hold for them on the plain random inputs.
At 5 inputs, seeds got past (targeted / hardened): rate 8 / 8, retained_unobserved 0 / 3, weeks_between 1 / 1,
written_offset 0 / 1, the others 0 / 0.

## Properties

On one output (`check`):

- Kind 1: keys, types, and one retention entry per number in `days`, in order.
- Kind 1: each week is a date written YYYY-MM-DD and a Sunday; neighbours are 7 days apart; the first and last cohort have users.
- Kind 1: no cohort lies further from the events than a week and an offset.
- Kind 1: 0 <= retained <= observed <= users; observed never grows with the day.
- Kind 2: the cohorts hold at most as many users as have an event of an activity type.
- Kind 1: a rate is null only if observed is 0; it is from 0 to 10000; never above the exact share; at least half of it;
  a larger share never has a lower rate.

On a changed input (`compare`), all kind 3:

- "same report": ignored or irrelevant events and users added, times and user offsets moved against each other, times written with
  other offsets, order changed. The report must be equal.
- "new users": three users added with known start, return and end, on or next to week and day edges. The counts must grow by
  exactly what each adds, all else stays, and new weeks between are empty with rate null.
- "events twice": every event listed twice. Day 0 has retained = observed; nothing else changes.
- "copied users": every user 2 or 3 times, whole weeks moved, other days. Counts scale, rates stay, weeks move.

Points for the reviewer:

- The two rate bounds are deliberately loose together (half the share to the share). They leave one value only where retained is
  0, or where the share is so small that few whole numbers fit.
- "new users" and "events twice" fix some counts of the changed output, from the old output and the known change.
- The name of a "new users" change carries the week and days that each added user affects, as `compare` gets no other record of
  them.

## What no allowed property could catch

- A rate that is a little too low, such as one cut to whole percents or off by one through floating point. An exact lower bound
  would pin the rate. The ordering and scaling properties catch only some of these. The targeted grader can see them.
- The null rate for observed 0 is asserted only for empty weeks that a new user creates, not as a rule on every output.

## Deviations

- None from the brief. A throwaway script in `scratch/stats.py` checked that generated and changed inputs are allowed and that
  `changes` leaves its input as it is. It runs no solution. No wrong solution was written or run outside the round.

**Outside this folder:** nothing was opened, listed or searched. The session's starting context did include the repository's and the
user's CLAUDE.md, which describe the study in general; they hold no task answers or hidden bugs.
