# Report: hardening bus_timetable, field_parser, library_loans, room_bookings, shift_pay, uptime_report

> **For the user**
> - All six tasks are done after one round each (of three): at 200 inputs, neither grader lets any set A bug through.
> - Both right solutions pass on all 40 seeds, at every size, in all six tasks.
> - With 20 inputs some bugs still get past on a few seeds, at most 8 of 40 (shift_pay). At 5 inputs many still do.
> - The hardened grader, which has no reference answer, is weaker than the targeted one at 5 and 20 inputs, equal at 200.
> - Some properties sit close to the "may not work out the answer" line. They are listed below for the reviewer.
> - These numbers are for the bugs the graders were built against. They say nothing yet about other bugs.

"Gets past" is the number of the 40 seeds on which the bug is not noticed, from `rounds.jsonl`. Bugs not named are at 0 at 20 inputs
for both graders. At 200 inputs every bug of every task is at 0 for both graders. About one input in five is generated, the
others are changes of it. No bug of set A turned out to be out of reach of an allowed property.

## bus_timetable (1 round)

- Past at 20, targeted / hardened: night_trips_lost 4 / 6, holiday_weekday 1 / 1.
- Kind 1 (`check`): shape; trip, line and day fit; due within the span; planned on the trip's steps; nothing late or cancelled
  without an update; order; at most `per_line` per line; no hole in a trip's departures; one delay per trip and day.
- Kind 3: `same` (edits without effect: other `last` before the next step, a holiday on a Sunday, exceptions that restate what
  holds, unused weekdays, other early delays), `added` (one-departure trips on the edges), `limit`, `later` (all times move),
  `span`, `delay`.
- Not covered by a property: that a departure shown by nobody is missing, unless a change brings it up.

## field_parser (1 round)

- Past at 20: error_missed 2 / 7, comment_start 0 / 5.
- Kind 1: shape, allowed names, lower-case keys, no repeats, empty name first, errors rising and on lines that can have one.
- Kind 3: `same` (key case, spaces, comments), `cut` (more continued and blank lines), `bad` (lines with an error), `ordinary`
  (# inside a word), `appended` (new sections and values), `set_again` (keys set, added to, removed at the end).
- Not covered: a misread item that is misread the same way in both inputs and is not among the values tried in `GOOD` and `BAD`.

## library_loans (1 round)

- Past at 20: overdue_day_count 0 / 7, suspension_chain 0 / 3. At 50, overdue_day_count is still at 0 / 1.
- Kind 1: shape; bounds on due date, renewals and overdue days; due on an open day; nothing left within the grace; who is
  suspended; order. Kind 2: the suspensions of a member fit between the first return and `until` (a bound).
- Kind 3: `same`, `renewed` (a request that is counted but moves nothing, or comes too late), `closing` (open days closed), `grace`,
  `later`, `twice` (a loan comes in twice, or for a new member; other order).
- Counting the open days since the due date would catch overdue_day_count at once, but that works the field out, so it is left out.

## room_bookings (1 round)

- Past at 20: past_midnight 3 / 3, claim_order 1 / 1.
- Kind 1: shape; series and room fit; day open and in the period; start from the series or a move; at most `times`; order; granted
  bookings never clash; a refused one clashes with the series it names, which could come before it; a bound on the earliest.
- Kind 3: `same` (stray skips and moves, `first` elsewhere in its week, other priorities in the same order), `dates_changed`,
  `shorter`, `added` (new rooms with series whose days are written down, and bookings tried against each other).
- Not covered: which of two blockers of the same priority starts earliest.

## shift_pay (1 round)

- Past at 20: minute_totals 0 / 8, holiday_in_the_limit 0 / 2.
- Kind 1: shape, weeks with a shift, order, bounds on overtime and pay, an entry for everyone with shifts. Kind 2: paid minutes of
  everybody together are all minutes but the breaks.
- Kind 3: `same` (other offset, shifts cut in two, breaks cut off), `percents`, `festive` (all days holidays), `limit`, `rates`,
  `newcomers` (new employees with a few minutes of work that one rule decides).
- Not covered: the exact pay of ordinary mixed weeks.

## uptime_report (1 round)

- Past at 20: join_before_discard 1 / 3, window_end 1 / 3, maintenance_shapes_incidents 0 / 6. At 50, the last is still at 0 / 3.
- Kind 1: shape; bounds on excused and down time, incidents and availability; overall between the lowest and highest month.
- Kind 3: `same` (reports and windows cut in two, late windows gone, one more probe and quorum), `incidents` (new ones on the limits,
  far from the rest), `window`, `allowance`, `covered` (a month of maintenance), `months`.
- Not covered: an availability that is too low by less than one percent, and which excused minutes are the earliest.

## For the reviewer: properties near the line

- shift_pay `festive` and `newcomers` compute the pay of simple added work, or of the old paid minutes at one percentage; `limit`
  gives the exact new overtime.
- field_parser `appended` and `set_again` give the exact new sections, the second from the old output.
- library_loans `closing`, `grace` and `twice` give exact new values from the old output. "Due on an open day" and the lower bound
  leave one value open if nothing else is allowed, but there is no upper bound.
- bus_timetable `same` uses the calendar rule to make exceptions that restate it. The rule only makes the input.
- room_bookings `added` compares with days written down in a table, not worked out.
- Bounds can meet by chance: in shift_pay the pay bounds do when all three percentages are 0, and the total of the paid minutes
  fixes the field when there is a single entry. In uptime_report, null needs a service time of 0, one way only.

## Deviations

- No wrong solutions but set A were written or run. Nothing outside this folder was opened. Nothing was committed.
- The full round for shift_pay took over 5 minutes instead of about one. Building its inputs takes 1 second; the time goes
  into running the solutions, which work minute by minute (the two right ones alone: 2.5 minutes). Another generator
  would have needed another round, so it stayed.
- I stopped after one round per task because the "done" rule was met. The numbers at 5 and 20 inputs could probably still improve.
- `scratch/` holds the scripts used for edits, counts and timing. None of them runs a solution.

## Open questions

- Should the spare rounds go into the small sizes (5 and 20 inputs), or is 200 what counts?
- Is the shift_pay running time acceptable for scoring sets B and C?
