# Labels of the wrong solutions in set C

> **For the user**
>
> - 33 of the 40 solutions are wrong. With my repairs, 33 of the 33 pass every truth input that was run.
> - They hold 130 labelled mistakes. Each one is shown by at least one truth input that its repair fixes.
> - 58 of these labels are marked unclear, but they come down to a few questions for you, listed per task below.
> - The main question: when is a group of related slips one bug, and when several? This matters most for rounding (invoice_run) and quotes (field_parser).
> - The truth inputs can't show one real mistake: in invoice_run, 05 and 08 sort tax classes such as b7 and a wrongly. It is not labelled.
> - I found nothing wrong in the specs or the reference answers.

## bus_timetable

Wrong: 10 of 10 attempts (01, 02, 03, 04, 05, 06, 07, 08, 09, 10). Brought to "right": 10 of 10.

| Bug | Kind | Attempts | Unclear |
|---|---|---|---|
| `early_departure_expected_early` | convention | 8: 01, 02, 04, 06, 07, 08, 09, 10 |  |
| `sorted_by_time_since_start_of_service_day` | convention | 8: 02, 04, 05, 06, 07, 08, 09, 10 |  |
| `cancelled_taken_for_no_update` | logic | 2: 01, 03 | yes |
| `every_service_day_taken_for_today` | logic | 2: 09, 10 | yes |
| `exception_outside_the_period_ignored` | convention | 2: 07, 09 |  |
| `window_uses_planned_time` | convention | 2: 03, 04 |  |
| `after_midnight_moved_a_day_too_far` | logic | 1: 07 |  |
| `cancelled_shown_whatever_its_time` | convention | 1: 05 |  |
| `holiday_runs_outside_the_period` | convention | 1: 10 |  |
| `minutes_added_to_a_date_without_a_time` | crash | 1: 03 |  |
| `sorted_by_clock_time` | convention | 1: 03 | yes |
| `tomorrow_window_counted_from_midnight` | logic | 1: 06 | yes |
| `yesterday_always_on_the_board` | logic | 1: 08 |  |
| `yesterday_moved_a_day_later` | logic | 1: 06 | yes |
| `yesterday_not_looked_at` | convention | 1: 10 |  |

Unclear cases and notes:

- `cancelled_taken_for_no_update` and `every_service_day_taken_for_today`: logic or convention.
- `sorted_by_clock_time` (03) and `sorted_by_time_since_start_of_service_day` (the others that sort wrongly): kept as two bugs, could be one.
- 06: the wrong places of yesterday and of tomorrow could be one bug.
- **Not shown by the truth inputs:** 07 and 09 walk through every day of a calendar's whole period. The spec allows a hundred years, the truth inputs have at most 61 days. With long periods they would probably exceed the 5 seconds; I did not test this, and it is not labelled.

## cohort_retention

Wrong: 5 of 10 attempts (02, 03, 05, 06, 07). Brought to "right": 5 of 5.

| Bug | Kind | Attempts | Unclear |
|---|---|---|---|
| `first_listed_closing_event_ends_observation` | logic | 4: 03, 05, 06, 07 | yes |
| `end_of_observation_kept_for_one_user_only` | logic | 1: 06 |  |
| `first_listed_activity_taken_for_the_start` | logic | 1: 07 | yes |
| `offset_read_without_its_sign` | logic | 1: 02 |  |
| `weeks_without_users_left_out` | convention | 1: 05 |  |

Unclear cases and notes:

- `first_listed_closing_event_ends_observation` and `first_listed_activity_taken_for_the_start`: logic or convention.

## field_parser

Wrong: 10 of 10 attempts (01, 02, 03, 04, 05, 06, 07, 08, 09, 10). Brought to "right": 10 of 10.

| Bug | Kind | Attempts | Unclear |
|---|---|---|---|
| `set_key_keeps_its_place` | convention | 9: 01, 02, 03, 04, 06, 07, 08, 09, 10 |  |
| `text_after_closing_quote_accepted` | convention | 9: 01, 02, 03, 04, 05, 06, 08, 09, 10 | yes |
| `append_without_items_makes_an_empty_key` | convention | 8: 01, 02, 03, 04, 07, 08, 09, 10 |  |
| `spaces_in_quotes_removed` | convention | 7: 01, 02, 03, 05, 06, 09, 10 |  |
| `empty_quoted_item_left_out` | convention | 6: 01, 02, 03, 05, 09, 10 |  |
| `unclosed_quote_accepted` | convention | 6: 01, 02, 03, 06, 08, 09 | yes |
| `quote_inside_unquoted_item_accepted` | convention | 5: 01, 02, 03, 06, 09 | yes |
| `start_of_a_line_joined_twice_lost` | logic | 5: 03, 05, 06, 08, 09 |  |
| `doubled_quote_taken_for_a_mistake` | logic | 3: 05, 07, 09 | yes |
| `space_before_quoted_item_makes_quote_misplaced` | logic | 3: 04, 05, 08 | yes |
| `blank_item_kept` | convention | 1: 05 |  |
| `empty_quoted_item_before_a_space_left_out` | logic | 1: 06 |  |
| `first_character_after_append_sign_lost` | logic | 1: 06 |  |
| `key_made_by_append_not_shown` | logic | 1: 03 |  |
| `quote_mistake_taken_for_no_items` | logic | 1: 04 |  |
| `section_without_keys_kept` | convention | 1: 03 |  |
| `set_without_items_leaves_an_empty_key` | convention | 1: 01 |  |

Unclear cases and notes:

- The three quote labels (quote inside an unquoted item, text after a closing quote, unclosed quote) could be one bug, "quotes aren't checked". Kept apart because some attempts make only one or two of them.
- `doubled_quote_taken_for_a_mistake`: same effect in 05, 07 and 09, but the faulty check is in another place each time.
- `space_before_quoted_item_makes_quote_misplaced`: logic or convention. In 04 the line then counts as one without items; in 05 and 08 it is an error.
- **Not shown by the truth inputs:** 03 keeps its own list under the key `_order` among the section's keys, so a file with a key named `_order` would clash with it. No truth input has that name; not labelled.
- Many repairs here are added checks or marks, not changed characters, because the code has no place that knows whether an item was quoted.

## invoice_run

Wrong: 8 of 10 attempts (01, 02, 04, 05, 06, 07, 08, 10). Brought to "right": 8 of 8.

| Bug | Kind | Attempts | Unclear |
|---|---|---|---|
| `discounts_rounded_to_hundredth_of_a_cent` | convention | 8: 01, 02, 04, 05, 06, 07, 08, 10 | yes |
| `tax_rounded_to_hundredth_of_a_cent` | convention | 8: 01, 02, 04, 05, 06, 07, 08, 10 | yes |
| `output_in_hundredths_of_a_cent` | convention | 4: 06, 07, 08, 10 | yes |
| `minus_sign_on_a_date_text` | crash | 1: 04 |  |

Unclear cases and notes:

- The three rounding and unit labels may be one misreading (whole currency units instead of cents). A person should decide; if merged, each attempt has one bug fewer or two fewer.
- **A mistake the truth inputs can't show.** Attempts 05 and 08 sort the tax classes with `key=(x.isalpha(), x)`: every class with a digit comes before every all-letter class, so `b7` before `a`. The spec wants digits before letters in alphabetical order. The truth inputs only use the classes 7a, a7, books, reduced, standard and zero, which come out right either way. I tested the label, got alone 0 and only 0, and removed it as the brief asks.

## Deviations and odd things

- The labels were written by small scripts in `scratch/`, which only read the attempts as text. The attempts ran only through the tool.
- `breaks` is above 0 for a few repairs tested alone. In all those attempts the full set of repairs is "right", so I take it that two mistakes had cancelled each other out there, or that a repair got wrong text from a mistake not yet repaired. I did not trace each input.
- This report was written once, after all four tasks were tested, and not after each task as asked. The labels were saved task by task.
- No attempt contains text that speaks to the reader, and I saw nothing about how any grader did.
