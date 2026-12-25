# Kinds of mistake: `cohort_retention`

From `tasks/cohort_retention/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| written offset | Input: UTC is the time written minus the offset written with it | It ignores that offset, adds it, or uses the user's own offset for it. |
| closing event | Observation: it ends at the user's earliest closing event if that is before `observed_until` | It ignores closing events, or uses the latest one. |
| end of observation | Observation: events at the end or after it are ignored | It still counts an event at exactly that moment, or later ones. |
| activity types | Activity: only types in `activity_types` count | It counts events of any type as activity. |
| start and returns | Activity: exactly one earliest event is the start, all others are returns | It counts the start as a return, or doesn't count other events at the same time. |
| cohort week | Cohorts: weeks run from Sunday to Saturday | It begins weeks on Monday, or names them by another day. |
| own calendar | Cohorts: the week is on a calendar in the user's own offset | It uses the week in UTC, or in the offset written with the event. |
| 24-hour days | Day N: 24-hour periods from the time of the start | It uses calendar days. |
| day edges | Day N: the moment it begins is part of it, the moment it ends is not | It puts a return at exactly N times 24 hours into the day before. |
| whole day observed | Day N: observed if the whole day lies before the end, which may be the moment it ends | It accepts a day that has only begun, or refuses one that ends exactly when observation ends. |
| retained unobserved | Day N: only a user observed on the day can be retained on it | It counts a return on a day that is not fully observed as retained. |
| weeks between | Output: every week from the earliest to the latest cohort is listed | It leaves out weeks without users. |
| cohort size | Output: `users` counts all users of the cohort, however long observed | It counts only users who are observed on some day or on all of them. |
| rate | Output: basis points, rounded down, `null` if nobody is observed | It rounds to the nearest number, divides by `users`, or gives 0 for `null`. |
