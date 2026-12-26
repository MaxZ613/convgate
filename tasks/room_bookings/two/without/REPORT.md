# room_bookings

Rounds used: 2 of 3. Both right solutions pass both graders on 40 of 40 seeds at 5, 20, 50 and 200 inputs.
After round 1 a rereading found one gap (`every` ignored in a monthly series) and added "month step". The rereading after
round 2 found nothing to change.

`tasks/` here has no wrong solutions, so the rounds measured only that right ones pass. How much is caught is not measured.

## Properties

Kind 1, in `check`: keys and types; known names; `blocked_by` null exactly for granted entries; days open and in the period;
each entry at a place and day the series could have (weekday or day of month, `first`, `stop`, `skip`, move targets; not
`every` or the count); no booking twice; at most `times` entries; one room per series; order of the list; order of equal
entries where priority or place decides; granted bookings of a room a length and a gap apart; the named blocker granted, in
the same room, within 1560 minutes, and not surely considered later.

Kind 2: none.

Kind 3, additions. Each is a new room with 1 to 3 series, and all other entries must stay as they are. At most two changed inputs
per generated one hold all that fit: gap kept, gap short, place, priority, moved later, series date, earliest (blocker),
refused (no obstacle), dropped (no obstacle), skipped, stop, moved in, short month, month step, calendar week.

Kind 3, other changes, up to 4 of 8 per input: no effect (new orders, `skip` and `moves` on non-dates), renamed, longer period,
day closed, date skipped, earlier stop, earlier first, first moved. In five of them (longer period, day closed, date skipped,
earlier stop, earlier first), a room that keeps the same bookings must keep the same entries.

## For the reviewer: the closest calls

- The distance between granted bookings uses length and gap. It is one-sided: it says nothing about when to refuse.
- Each addition states the entries of the new series only. "short month", "month step" and "calendar week" name one date each.

## What no allowed property catches

- For the input's own bookings, nothing says directly that a refusal was wrong (no real clash, or not the earliest blocker), or
  that an entry is missing. That would be working out the answer. Such mistakes show only through the changes and additions.
- So a mistake that needs a rare mix of rules inside one series, and that stays the same under every change, can pass.
- With 10 rooms or 20 series, or with no open day, no additions fit, and only the other changes are left.
- "short month" needs an open day 29 to 31 after a shorter month: about half of the generated inputs have one.

## Deviations and other notes

- `scratch/stress.py` ran the two right solutions directly on targeted, plain random and extreme allowed inputs (1,200 each in the
  last run): no rejection, no changed input that isn't allowed. It uses `valid.py` and `check.py`; the two files don't.
- I read `check.py` and both right solutions before writing. Nothing is copied or imported from them.
- I opened, listed or searched nothing outside this folder. The project's CLAUDE.md was in my context from the start,
  unasked. It describes the experiment, but shows no wrong solution, truth input or other grader.
- No wrong solutions were written or run.
