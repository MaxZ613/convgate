# Kinds of mistake: `utc_days`

From `tasks/utc_days/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| local day | Output: an event belongs to its day in UTC | It takes the date as written in `at`, or the date in the time zone of the PC. |
| offset sign | Input: local time is UTC plus the offset | It adds the offset to the local time instead of taking it off. |
| offset minutes | Input: an offset is HH hours and MM minutes | It uses only the hours of the offset. |
| negative minutes | Input: `-HH:MM` is minus both the hours and the minutes | It takes the hours as negative but the minutes as positive. |
| midnight | Input and Output: a day begins at `00:00:00` | It counts an event at exactly midnight UTC in the day before. |
| range ends | Output: `first_day` and `last_day` are both included | It leaves out the first or the last day of the list. |
| empty days | Output: a day with no events is listed with total 0 | It lists only days that have events. |
| other days | Output: events on other days are ignored | It adds events outside the range to the nearest day, or lists their days too. |
| day total | Output: `total` is the sum of `value` | It counts events, keeps one value per day, or leaves out negative values. |
| leap years | Input: dates are in the Gregorian calendar | It takes every fourth year as a leap year, 1900 and 2100 included. |
