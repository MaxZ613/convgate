# Room bookings

People book rooms in series, such as every second Tuesday. The booking system works out the single bookings of all series for a
period, settles which of them get their room, and lists the result.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"from": date, "to": date, "closed": [date, ...],
     "rooms": [{"name": str, "gap": int}, ...],
     "series": [{"id": str, "room": str, "priority": int,
                 "first": date, "repeat": "weekly" or "monthly", "every": int, "weekdays": [int, ...],
                 "times": int or null, "stop": date or null,
                 "start": time, "minutes": int,
                 "skip": [date, ...], "moves": [{"date": date, "to_date": date, "to_start": time}, ...]}, ...]}

Dates are strings `YYYY-MM-DD` and times of day are strings `HH:MM`, from `00:00` to `23:59`.

- `from` and `to` are the first and the last day of the period. Both belong to it, and `to` is not before `from`.
- `closed` holds the days on which the building is closed.
- `gap` is the number of minutes a room needs between two bookings.
- `room` is the name of one of the `rooms`. Names of rooms are all different, and so are the ids of series.
- `weekdays` holds different numbers from 1 for Monday to 7 for Sunday. It has at least one number for a weekly series and is
  empty for a monthly one.
- `minutes` is the length of each booking.
- `closed`, `skip` and `weekdays` are in no particular order and have no repeats. Within one series, no two `moves` have the
  same `date`.

Sizes: the period has at most 62 days. There are at most 10 rooms, 20 series and 50 closed days, and `skip` and `moves` have
at most 20 entries each. `every` is from 1 to 12, `times` from 1 to 200, `priority` from 1 to 9, `gap` from 0 to 120 and
`minutes` from 1 to 1440. All dates are real ones in the years 2000 to 2099, and the dates in one input are at most 1000 days
apart. Ids and names have 1 to 12 characters, all of them letters `a` to `z`.

## Dates of a series

A weekly series has a date on each of its `weekdays` in the calendar week that holds `first` and in every `every`-th
calendar week after that one. Calendar weeks run from Monday to Sunday. Days before `first` are not dates of the series, and
`first` itself is one only if its weekday is in `weekdays`.

A monthly series has a date on the day of the month of `first`, in the month of `first` and in every `every`-th month after
that one. In a month that has no such day, the series has no date.

`stop` is the day on which the series is over: only days before `stop` are dates of the series. `times` is the largest number
of dates the series has, counted from its earliest one. Either can be `null`, which means there is no such end. If both are
given, the series ends with whichever comes first.

## Skipped and moved dates

A series has one booking for each of its dates, except for the dates in `skip`. Skipped dates remain dates of the series
and are among the `times`.

An entry in `moves` moves the booking of the series date `date`: it is held on `to_date` at `to_start` instead, with the
same length. It is then a moved booking, even if its day and start stay the same. The new day doesn't have to be before
`stop`, and moving doesn't change the dates of the series. A date that is in `skip` and in `moves` is skipped. Entries in `skip` and `moves` for days that are not dates of the series have no effect.

All bookings that are not moved start at `start`.

## Bookings that take place

The day of a booking is the day on which it starts, after any move. A booking can run on into the next day.

Bookings whose day is closed or outside the period are dropped. They are not in the output and get in nobody's way.

## Who gets the room

Two bookings of the same room clash if they overlap or if there are fewer than `gap` minutes between the end of one and the
start of the other.

The remaining bookings are considered one after the other. A booking is granted if it clashes with none of the
bookings granted before it, and refused otherwise. They are considered in this order:

1. bookings with a higher `priority` number first;
2. with equal priority, bookings that were not moved before bookings that were moved;
3. then by the place of their series in `series`;
4. then, within one series, by series date, earliest first. For a moved booking this is the `date` it was moved from.

## Output

A list with one entry for each booking that was considered:

    {"date": date, "start": time, "room": str, "series": str, "granted": bool, "blocked_by": str or null}

- `date` and `start` say when the booking starts, after any move.
- `series` is the id of its series.
- `blocked_by` is `null` for a granted booking. For a refused one, it is the id of the series of the booking it clashed with.
  If it clashed with several bookings that were granted before it, the one that starts earliest is named.

The list is ordered by `date` and then `start`, earliest first, then by `room` in alphabetical order. Entries that are equal
in all three are in the order in which they were considered.

Objects have exactly the keys shown.
