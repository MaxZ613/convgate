# Labels of the wrong solutions, labeller 1

> **For the user**
>
> - All 25 wrong solutions were brought to "right" by small repairs: 17 for room bookings, 6 for cohorts, 2 for daily scores.
> - Together they hold 34 mistakes of 18 different sorts: 15 break a stated rule, 6 are slips in the code, 13 are crashes, hangs or a wrong shape.
> - The most common one (10 of 17 room solutions): a series without an end is worked out for thousands of years, until an error or the time limit.
> - The same misreading came back in several solutions four times, such as filling up empty days with earlier ones (both daily solutions).
> - For 6 of the 18 sorts, "rule", "slip" or "crash" is a close call; for 4 more, a note says how I counted. All are listed below.
> - I found nothing wrong in the specs or the reference answers.

Counts of inputs below come from the label tool, which looks at a part of the truth inputs.

## room_bookings: 17 wrong, 17 brought to "right", 25 mistakes

| bug | kind | attempts |
|---|---|---|
| endless_series_never_cut_off | crash | 10: 01 03 04 05 07 09 10 12 13 14 |
| ties_in_order_of_series | convention | 3: 06 07 12 |
| dates_after_period_lost | convention | 2: 11 16 |
| day_ignored_in_clash | logic | 2: 04 15 |
| rooms_in_order_of_input | convention | 1: 06 |
| endless_series_ends_at_once | convention | 1: 08 |
| skipped_and_moved_still_held | convention | 1: 17 |
| monthly_ends_after_second_month | logic | 1: 02 |
| moved_start_kept_for_later_dates | logic | 1: 10 |
| month_without_day_jumps_to_january | logic | 1: 13 |
| month_without_day_crashes | crash | 1: 10 |
| returns_text_of_the_list | crash | 1: 13 |

Unclear:

- `endless_series_never_cut_off`: one slug for errors past the year 9999 and for running out of time. In 04, 05, 13 and 14 it shows only
  in monthly series, in 01, 03, 07 and 09 only in weekly ones, in 10 and 12 in both.
- `day_ignored_in_clash`: logic, but it can be told as another rule ("only the time of day counts").
- `endless_series_ends_at_once`: convention, but a comment in the code calls it a guard for a case that "shouldn't happen".
- `returns_text_of_the_list`: crash (wrong shape), but "must be a JSON value" may have been read as "must be JSON text".
- `month_without_day_crashes`: crash; the code means to leave such months out, but fails one step before.
- `dates_after_period_lost`: in 16 it happens only to series without an end, in 11 to all. Same wrong rule, so one slug.

## cohort_retention: 6 wrong, 6 brought to "right", 7 mistakes

| bug | kind | attempts |
|---|---|---|
| ties_with_start_not_returns | convention | 3: 01 02 05 |
| first_listed_closing_event | convention | 1: 06 |
| weeks_without_users_missing | convention | 1: 06 |
| offset_sign_cut_off | logic | 1: 03 |
| user_offset_minutes_cut_wrong | crash | 1: 04 |

Unclear:

- `first_listed_closing_event`: could be logic, as the code takes a minimum but leaves the loop too early.
- `user_offset_minutes_cut_wrong`: could be logic, a slip in cutting a text that always shows as an error.
- `offset_sign_cut_off`: it shows in two ways (plus read as minus, tens of the hours lost), counted once as one repair removes both.

## daily_z: 2 wrong, 2 brought to "right", 2 mistakes

| bug | kind | attempts |
|---|---|---|
| earlier_days_fill_empty_ones | convention | 2: 01 02 |

Unclear: in 01 the search back has no limit, so most failures show as an error; in 02 it ends `lookback` days before `first_day`. The wrong
rule is the same, so it is one slug.

## Deviations and oddities

- **Seen in the code, but not shown by a truth input, so not labelled:** 06 also loses dates more than about a week after the period that are moved back
  into it (the bug `dates_after_period_lost`). I labelled it first and removed it, as the tool gave 0 for both numbers. 02 stops looking 400 days
  after the period (or after `stop`, if later), though the spec allows moves of dates up to 1000 days away.
- In 13, `breaks` is above 0 for two repairs (42 and 148). As far as I can tell these are no new failures: the first check stopped after five time-outs and left 148
  inputs of 13 not run, so failures there aren't in the saved list and count as new. With all repairs, no input fails.
- For 03 only 6 failures were saved and 278 inputs were not run, so its numbers are small.
- In 04 and 13 some mistakes have `alone` 0, as another mistake hides them; `only` shows them.
- The repairs for endless series stop about 1000 days after `first`, as the spec puts all dates of an input within 1000 days.
- The runs for room_bookings took most of the time, as some versions work out thousands of years per input.
- No attempt holds text that speaks to the reader, and I saw nothing about how a grader did.

## Could I tell which solutions come from the same model?

Only by style, as a guess that I didn't test. In room_bookings I see three groups:

- 01 06 07 09 11 12 16: short helpers with a leading underscore, compact code, "clash if intervals within gap" tests. All ties and lost-date
  bugs are here.
- 02 03 04 05 08 14 15 17: helpers without the underscore, or inside `solve`, and long comments that think aloud ("shouldn't happen per spec").
- 10 13: one long function, `strptime` everywhere, `times or` a large number.

In cohort_retention, 01 02 04 05 look alike and like the second group; 03 and 06 (`defaultdict`, unused `json`, docstrings or helpers at the end) look like the
third. In daily_z, 02 fits the second group and 01 perhaps the third. A labeller could therefore partly guess the source.
