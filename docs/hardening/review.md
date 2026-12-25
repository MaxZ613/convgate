# Review of the properties

All 24 `properties.py` files were read in full, each with its spec and generator. Nothing was run: the judgement on "can
reject a right answer" comes from reading, not from testing. A property is counted here as one failure message in `check` or
`compare` (counted by a script that parses the files). Some strikes hit an edit behind a message, or a case of it, not all of it.

| Task | Properties read | Strikes |
|---|---|---|
| bus_timetable | 27 | 2 |
| click_sessions | 22 | 1 |
| cohort_retention | 19 | 1 |
| daily_z | 12 | 0 |
| field_parser | 24 | 0 |
| grade_book | 24 | 2 |
| invoice_run | 28 | 0 |
| irrigation_plan | 26 | 1 |
| library_loans | 26 | 0 |
| loan_schedule | 37 | 0 |
| port_rules | 20 | 0 |
| rating_update | 24 | 0 |
| room_bookings | 19 | 2 |
| rota_handover | 24 | 1 |
| season_table | 25 | 0 |
| sensor_rollup | 23 | 0 |
| shift_pay | 25 | 2 |
| stock_expiry | 26 | 0 |
| survey_scale | 41 | 0 |
| trailing_stats | 24 | 0 |
| uptime_report | 25 | 0 |
| utc_days | 9 | 0 |
| version_pick | 20 | 0 |
| window_top | 10 | 0 |
| **Total** | **560** | **12** |

The line used for all tasks, where the brief leaves room:

- Struck: the code puts together several rules of the spec on generated rows to get a value, whether it compares that value with
  the output or hands it back in as input.
- Kept: a change that needs one rule (another spelling of the same thing), an added block whose answer depends only on how it
  was built and on the settings, and a new output derived from the old output by one stated rule.

No property was found that rejects a right answer.

## Strikes

### 1. bus_timetable, `properties.py` 107-110 and 132-136 (`restated` in `same`)
- Rule: an added case that has to be worked out.
- Why: `restated` combines weekdays, the holiday rule and the period to decide whether a generated calendar runs on a day. The
  result goes in as an exception, so the property compares the solution with a complete solver of that part of "Service days".
- Removal: lines 132-136 (the loop that adds exceptions) and the function `restated`, 107-110. The rest of `same` stays.

### 2. bus_timetable, 98-101 (a departure missing before the first or after the last one shown)
- Rule: works out a field, as a condition that holds exactly when the spec's rule does.
- Why: together with 63, 70 and 72 these lines fix the exact set of departures of every trip and day shown: from the first one
  after `now` to the last one within `within` and `last`, both edges tight. Less clear-cut than the others: a trip that is
  missing altogether is not noticed, and the delay is read from the output.
- Removal: lines 98-101 (`open_end` in 93 is then unused). The hole check, 96-97, stays.

### 3. click_sessions, 203-204 and 208-213 (the end after an added `leave`)
- Rule: an added case that has to be worked out, and one that depends on the generated rest.
- Why: the code takes each user's last event after filling in users, tests `idle` and `max_length`, asks whether the session was
  closed, and gets the new `end`, in many cases as a single value.
- Removal: lines 203-204 and 208-213. Lines 205-207 stay; they already leave the last `end` out.

### 4. cohort_retention, 155-162 (added users when there are no closing types)
- Rule: works out a field (`week`) for a moment that depends on the generated rest.
- Why: the start is counted back from `observed_until`, and the code then turns it into the user's own offset and goes back to the
  Sunday, which is the spec's way to `week`. With closing types the Sunday is chosen first and only read off; that part stays.
- Removal: replace 155-162 by `if not closing: continue`.

### 5. grade_book, 104-108 (late work entered as on time, in `_rewritten`)
- Rule: an added case that has to be worked out, on generated marks.
- Why: days late, `late_percent` of `max` and the cap at half the points give the points after the deduction. That is all of the
  late-work rule; the result is handed in as an on-time mark.
- Removal: in 104-110, leave every late mark as it is (`new, late_left = dict(mark), True`) and move the date only of marks that
  were on time, with their points unchanged. The other edits of `_rewritten` stay.

### 6. grade_book, 226-227 and 234-235 (exact rise after bonus points)
- Rule: an added case with a calculation that depends on the generated rest.
- Why: `_rises` (156-167) adds up `max` over the generated regular assignments, after checking drops, due dates and excuses, and turns
  points into tenths. The result must then be exactly `min(1000, old + up)`, and the total must rise by the weighted share, given
  as two bounds at most one apart.
- Removal: lines 226-227 and 234-235 (219, 225, 228 and 229 are then unused). Lines 221-222 and 236-237 stay.

### 7. irrigation_plan, 140-143, `"guestwet"` in 207, and 209-210
- Rule: an added case with several steps that depends on the generated rest.
- Why: the zone's `minutes` are solved so that the percentage, rounded up, less `minutes_per_mm` times all the generated rain is
  exactly `min_run`, or one less. Both sides of the limit are then demanded.
- Removal: lines 140-143, `"guestwet"` in the set in 207, and 209-210 (132 is then unused). `guesttoolong`, `guestshort` and
  `guestleast` stay.

### 8. room_bookings, the change `dates_changed`: 106-129, 177-192, 281-297
- Rule: works out a field (`date` of a booking) for generated series.
- Why: `sure_dates` and `plain_dates` follow `first`, `weekdays`, `every`, months without the day, `stop`, `times`, `skip`, `moves`,
  `closed` and the period to days that must have a booking. Line 291-292 demands exactly that booking in the answer.
- Removal: `dates_changed` from the list in 260, with the functions named above.

### 9. room_bookings, 100-103 and 147-148 (`is_never` for all days of the period, in `same`)
- Rule: works out a field, turned round.
- Why: for a weekly series without `times`, `is_never` is false exactly on the dates of the series: `first`, `stop`, weekday and
  every `every`-th week. Skips and moves put on the other days compare the solution with that.
- Removal: `days = []` in place of 147-148, and lines 100-103. The days in 150 (`stop`, `first - 1`, `first - 7`) need only 98-99
  and stay.

### 10. rota_handover, 168-172, 306-313 and 317-318 (the added swap)
- Rule: an added case with several steps that depends on the generated rest.
- Why: the code reads who has the two turns, works out whether each is free (turn times against the generated days off), decides
  whether the swap is void, exchanges them and puts covers on top. That is the whole section "Swaps".
- Removal: lines 168-172 (keep `swaps = data["swaps"]`), 306-313, 317-318, and `_is_off`, 334-337. The added cover stays.

### 11. shift_pay, 321-322 (pay of new employees)
- Rule: an added case with several steps that depends on the generated rest.
- Why: `pay` is worked out from the generated holidays, the weekly limit, night work, the highest percentage, the rate and the
  rounding: a small solver of "Extras" and "Rounding".
- Removal: lines 321-322 (the percentages in 313 and 315-317 are then unused). The checks of week, paid and overtime minutes stay.

### 12. shift_pay, 251-255 (pay when every day is a holiday)
- Rule: works out a field for a generated input.
- Why: the exact `pay` of every entry of the changed input is calculated as paid minutes times rate times percentage, rounded. The
  minutes are read from the output, so this is milder than strike 11.
- Removal: lines 251-255. Lines 246-250 stay.

## Closest calls that were kept

1. season_table 133-171 (`nwin`, `nmore`, `nsolo`): two steps for a value, but only from the settings and the block as built, with no
   generated result in it. The closest of all: a stricter reading of "several steps" strikes 154-155 and 169.
2. version_pick 284-294 (`meets`): one sentence of the spec for the one added limit, used on the old output, not on the releases.
3. invoice_run 87-92 (`volumes`, `tier_index`): finds tiers that no volume falls in; it only chooses what to change and never gives
   a discount or an amount.
4. click_sessions 83-94 with 121-140 (users filled in): one sentence of the spec, though on generated events.
5. survey_scale 127-174 (new people): all item scores of a scale are alike or half and half by design, so the score is one
   multiplication and the rounding.
6. room_bookings 210-220 (`DATES`): constants that take several sentences to check, but the code calculates nothing. The nine
   rows were checked by hand and are right.
7. field_parser 253-266 (keys set again): one of two stated rules, used on the old output.
8. stock_expiry 299-309 (added batches in the count): one or two sentences for each batch, all dates chosen relative to the count.
9. grade_book 255-267 (grade against minimums): the step down is read off results in the output; the bounds leave room for rounding.
10. rota_handover 340-363 (days off added): a planning argument in several steps, but the answer is read off how the block was built.

## Not checked

- Nothing was run, so neither the strikes nor the kept properties were tried on a solution, and the removals are untested.
- Only the given folder was looked at, so whether a removal leaves other files with something unused is not known.
