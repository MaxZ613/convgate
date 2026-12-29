# Do the other tasks' truth inputs have gaps too?

*2026-12-28. Found by four AI agents, each with 5 or 6 tasks, who read the spec, the input generator and the references, and no model's answer. Claude rechecked the main examples. This is the list as it was before
anything changed. All 19 gaps were closed on 2026-12-29; what came of it is in [answer-key.md](answer-key.md).*

## In short

- **14 of the 23 other tasks have a gap** where a plausible mistake could count as right, or nearly so. There are 19 such gaps, 5 of them likely to matter. 9 tasks have none.
- **12 of the 19 are rounding slips.** The spec asks for an exact result, and ordinary decimal arithmetic misses it only at particular values. Random inputs rarely hit those.
- **We don't know yet whether any answer was judged wrongly.** The agents didn't look at the answers on purpose: the new inputs must come from the spec, not from what would flip.

## The gaps

"Caught by" is how many of the 3,000 truth inputs notice the slip. The likelihood that a programmer slips there is a judgement.

| Task | What could slip through | Caught by | Likely? |
|---|---|---|---|
| `uptime_report` | availability a thousandth of a percent too low, from floats, after 10 or more days down | 0 | high |
| `sensor_rollup` | percentile position one too high, from floats, with 25 or more readings | 0 | high |
| `cohort_retention` | rate a hundredth of a percent too low, from floats, with 40 or more users; ours have at most 14 | 0 | high |
| `grade_book` | a result exactly at a limit such as 58 falls just below it and gets the lower grade | 0 | high |
| `grade_book` | an exact half of a tenth rounded down | 3 to 14 | high |
| `library_loans` | holidays after today are ignored when a due date or check-in falls on one | 0 | medium |
| `irrigation_plan` | a minute too many, for example 110% of 50 minutes | 0 | medium |
| `survey_scale` | a score on an exact half comes out one too low, with 15 or more questions and missing answers | 0 | medium |
| `uptime_report` | one month without service time makes the whole report null, or crashes it | 0 | medium |
| `uptime_report` | reports decades apart use up the memory | 0 | medium |
| `field_parser` | a long line with an error at its end takes too long | 0 | medium |
| `invoice_run` | an exact half cent at rates such as 7% goes the wrong way | 1 to 2 | medium |
| `loan_schedule` | an exact half cent of interest goes the wrong way | 1 to 9 | medium |
| `grade_book` | a tie between two marks is missed after a late deduction, so the wrong one is dropped | 1 | medium |
| `shift_pay` | a week that ends on half a cent is a cent short; it depends on how the pay is added up | 3 to 195 | medium |
| `port_rules` | the rule with the longest single stretch wins, not the one with the most ports | 9 | medium |
| `click_sessions` | sessions of one user that start together end up in the wrong order | 10 | medium |
| `rating_update` | a first rating below 0 is rounded the wrong way | 11 | medium |
| `field_parser` | `+=` inside a value is read as an operator | 19 | medium |

**No gap worth fixing:** `bus_timetable`, `daily_z`, `rota_handover`, `season_table`, `stock_expiry`, `trailing_stats`, `utc_days`, `version_pick`, `window_top`.

## What this check doesn't cover

- Only the slips the agents thought of, about 20 to 50 per task. There may be others.
- `room_bookings` was not gone through again after its own fix.
- Time and memory at the largest allowed sizes were mostly not tried.

*What we will ask of the results is fixed in [answer-key-plan.md](answer-key-plan.md).*

## If we extend the inputs

The same steps as for `room_bookings`, with the rule written down before any answer is run:

1. Add inputs for all 19 gaps, after the old ones, so the old ones and their numbers stay as they are. `field_parser`'s second reference is far too slow on long lines with an error and needs a fix first.
2. Run the hand-written solutions, then all answers of all models on the 14 tasks, in Docker.
3. An answer that fails becomes wrong, whichever model wrote it. Answers already wrong are repaired and run again, so that hidden mistakes are counted for every model alike.
4. Recompute the reports with the numbers before and after. The first study's checked labels stay, and what is found later goes in its own file.

This can also change the first study: 47 of Haiku 4.5's 240 answers count as right, and some may not be.
