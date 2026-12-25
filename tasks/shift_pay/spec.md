# Weekly pay from clocked shifts

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

The function turns the shifts recorded by a site's time clock into the amount each employee is paid per week.

## Input

    {"site": {"utc_offset": str, "holidays": ["YYYY-MM-DD", ...]},
     "rules": {"break_after": int, "break_minutes": int, "weekly_limit": int,
               "night_percent": int, "overtime_percent": int, "holiday_percent": int},
     "employees": [{"id": str, "rate": int}, ...],
     "shifts": [{"employee": str, "start": str, "end": str}, ...]}

- `utc_offset` is `+HH:MM` or `-HH:MM`. The site keeps this offset all year.
- `holidays` are dates at the site, in no particular order and without repeats. The list may be empty.
- `break_after`, `break_minutes` and `weekly_limit` are in minutes.
- `rate` is in cents per hour.
- `start` and `end` are recorded in UTC, to the minute, and written `YYYY-MM-DDTHH:MMZ`. A shift covers every minute from
  `start` up to, but not including, `end`.
- `shifts` is in no particular order and may be empty. Each one belongs to an employee in `employees`, whose ids are all
  different. An employee may have no shifts.
- Two shifts of the same employee never overlap. One may start at the minute another ends; they are still two shifts.
- Sizes: at most 20 employees, at most 100 shifts and at most 50 holidays. A shift lasts from 1 minute to 24 hours.
  `break_after` is from 60 to 1440, `break_minutes` from 0 to 60, `weekly_limit` from 0 to 10080, each percentage from 0
  to 200, and `rate` from 1 to 20000. The offset is from `-12:00` to `+14:00`. An id has 1 to 20 characters, all of them
  lower-case letters `a` to `z` or digits. Every date in the input is a real calendar date in the years 2000 to 2099.

## Site time

Site time is UTC plus the site's offset. Days, weeks, holidays and night hours are all in site time.

A day begins at 00:00. A week begins on Sunday at 00:00 and is named by the date of that Sunday. Every minute of work belongs
to the day and the week in which it is worked, so a shift that runs past midnight can add to two days and to two weeks.

## Breaks

A shift that is longer than `break_after` minutes, measured from `start` to `end`, includes one unpaid break of
`break_minutes` minutes. The break is the last `break_minutes` minutes of the shift. A shift of `break_after` minutes or
less has no break.

All minutes of a shift outside its break are paid minutes. Break minutes are not paid and count towards nothing below.

## Overtime

Overtime is worked out for each employee and each week. The employee's paid minutes of the week are taken in the order in
which they were worked. The first `weekly_limit` of them are regular time and all later ones are overtime.

Paid minutes on a holiday are left out of this count: they use up none of `weekly_limit` and are never overtime.

## Extras

A paid minute earns `rate / 60` cents. On top of that it can earn an extra, which is a percentage of the same amount:

- `night_percent` for a minute of night work. Night runs from 22:00 to 06:00. The minute that begins at 22:00 is night work
  and the minute that begins at 06:00 is not.
- `overtime_percent` for a minute of overtime.
- `holiday_percent` for a minute on a holiday.

When more than one of these applies to a minute, the minute earns only the highest of the percentages that apply.

## Rounding

An employee's pay for a week is added up exactly and then rounded once to whole cents. An amount exactly halfway between two
cents is rounded up.

## Output

A list of objects, one for each employee and week with at least one paid minute:

    {"week": "YYYY-MM-DD", "employee": str, "paid_minutes": int, "overtime_minutes": int, "pay": int}

- `week` is the Sunday on which the week begins.
- `paid_minutes` counts all paid minutes of the week, including those on holidays.
- `overtime_minutes` counts the overtime minutes, whether or not they earned `overtime_percent`.
- `pay` is in cents.

The list is ordered by `week`, earliest first. Entries of the same week are ordered by `employee`, compared character by
character, with digits before letters and a shorter id before a longer one that begins with it.
