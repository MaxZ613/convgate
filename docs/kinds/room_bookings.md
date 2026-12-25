# Kinds of mistake: `room_bookings`

From `tasks/room_bookings/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| week anchor | Dates of a series: calendar weeks from Monday, counted from the week of `first` | It counts periods of 7 days from `first`, or lets weeks begin on another day. |
| short month | Dates of a series: no date in a month without that day | It uses the last day of the month, or runs over into the next month. |
| stop day | Dates of a series: only days before `stop` | It takes `stop` itself as a possible date. |
| skipped in times | Skipped and moved dates: skipped dates are among the `times` | It adds a later date for each skipped one. |
| times start | Dates of a series: `times` is counted from the earliest date | It counts only dates in the period, or only bookings that take place. |
| stop after move | Skipped and moved dates: the new day need not be before `stop` | It drops a booking that was moved to `stop` or later. |
| skip against move | Skipped and moved dates: a date in both is skipped | It holds the moved booking although its date is skipped. |
| stray move | Skipped and moved dates: entries for other days have no effect | It makes a booking from a move whose `date` is not a date of the series. |
| day before move | Bookings that take place: the day after any move decides | It checks closed days or the period against the original date. |
| gap limit | Who gets the room: fewer than `gap` minutes is a clash | It refuses a booking that keeps exactly the gap, or doesn't ask for a gap at all. |
| past midnight | Bookings that take place: a booking can run into the next day | It looks for clashes only among bookings of the same day. |
| claim order | Who gets the room: priority, then not moved, then place in `series`, then series date | It orders by the wrong end of `priority`, by start time, or leaves out that moved bookings come later. |
| refused blockers | Who gets the room: only granted bookings are in the way | It lets a refused booking keep others out. |
| named blocker | Output: the clashing booking that starts earliest | It names the one that was granted first or has the highest priority. |
