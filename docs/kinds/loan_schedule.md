# Kinds of mistake: `loan_schedule`

From `tasks/loan_schedule/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| short month | Due dates: the last day of a month that is too short, otherwise the day of `first_due` | It keeps the shortened day for later months, or runs over into the next month. |
| working days | Payment dates: weekends and holidays are not working days | It ignores holidays, or moves on by one day without looking again. |
| month turn | Payment dates: never moved into another month | It takes the next working day even if that is in the next month. |
| period ends | Interest days: a period runs from due date to due date | It counts the days between payment dates. |
| 30-day months | Interest days: every month counts as 30 days, the year as 360 | It counts calendar days, or uses a year of 365 days. |
| month-end steps | Interest days: steps 1 and 2 | It leaves the end of February as it is in step 1, or always sets a `d2` of 31 to 30. |
| interest rounding | Interest amount: exact, rounded once, a half to the even cent | It rounds halves up, or rounds a step on the way. |
| earlier extras | Order of events: extra payments before the payment date come off before the interest, for the whole period | It works the interest out on the balance before them, or splits the period at their dates. |
| extras on the day | Order of events: extra payments on the payment date come off after the interest | It takes them off before the interest. |
| extras by payment date | Order of events: extra payments are placed by payment dates | It places them by due dates. |
| regular part | Principal: `principal / count`, rounded down, the same for the whole loan | It rounds another way, or works the part out again after an extra payment. |
| last payment | Principal: payment number `count` repays everything left | It repays only the regular part and leaves a remainder. |
| extra too large | Order of events: only as much of an extra payment is used as is owed | It lets the balance go below 0, or reports the whole amount in `extra`. |
| end of schedule | Order of events and Output: the schedule ends with the first payment that leaves a balance of 0 | It lists later payments of 0, or leaves out a payment whose principal part is 0. |
