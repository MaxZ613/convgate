# Kinds of mistake: `shift_pay`

From `tasks/shift_pay/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| site offset | Site time: UTC plus the site's offset | It works in UTC, or takes the offset off. |
| week start | Site time: a week begins on Sunday | It begins weeks on Monday or another day. |
| past midnight | Site time: each minute belongs to the day and week in which it is worked | It gives the whole shift to the day or week in which it starts. |
| break limit | Breaks: only shifts longer than `break_after` | It takes a break from a shift of exactly `break_after` minutes, or measures the shift without its break. |
| break place | Breaks: the last minutes of the shift | It puts the break at the start or in the middle, or spreads it. |
| break minutes counted | Breaks: they are not paid and count towards nothing | It pays them, or lets them use up `weekly_limit`. |
| overtime order | Overtime: minutes are taken in the order in which they were worked | It takes shifts in input order. |
| overtime scope | Overtime: worked out for each employee and each week | It counts minutes per day, or goes on counting into the next week or the next employee. |
| holiday in the limit | Overtime: holiday minutes use up none of the limit and are never overtime | It counts them like other minutes. |
| night hours | Extras: night is from 22:00 up to, but not including, 06:00 | It moves an edge by a minute, or forgets the hours before 06:00 or before midnight. |
| highest extra | Extras: only the highest percentage applies | It adds the percentages up, or prefers one kind of extra. |
| pay rounding | Rounding: once per employee and week, a half up | It rounds each shift or minute, or sends halves to the even cent. |
| minute totals | Output: `paid_minutes` includes holidays, `overtime_minutes` all overtime | It leaves holiday minutes out, or leaves out overtime that earned another percentage. |
| entries listed | Output: weeks with at least one paid minute, by week and then by employee | It lists a week without paid minutes, or orders by employee first. |
