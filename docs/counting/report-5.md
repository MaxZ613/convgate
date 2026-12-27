# Labels of the mistakes, batch 5

> **For the user**
> - All 30 wrong solutions of the five tasks are labelled, and all 30 pass every truth input the tool runs once their mistakes are repaired.
> - They hold 60 mistakes, which are 37 different bugs: 48 mistakes break a stated convention, 6 are slips of logic, 6 are crashes, time-outs or a wrong output shape.
> - The same bugs return often, such as orders after the count day being handled (5 of 7) and loan periods starting a day late (4 of 6).
> - I found nothing wrong in the specs or the reference answers.
> - Please look at two choices in the unclear cases: whether one habit that breaks two stated rules is two bugs (7 solutions would change
>   if not), and whether a slip that acts like another rule is a convention mistake (7 solutions).

## field_parser

7 wrong, 7 brought to right, 19 mistakes, 14 different bugs.

| Bug | Kind | Attempts | How many |
|---|---|---|---|
| `append_without_items_makes_key` | convention | 01, 03, 05 | 3 of 7 |
| `section_reset_each_time` | logic | 02 | 1 of 7 |
| `quote_never_closed_in_value` | logic | 04 | 1 of 7 |
| `equals_keeps_old_place` | convention | 05 | 1 of 7 |
| `spaces_in_quotes_stripped` | convention | 05, 06 | 2 of 7 |
| `quote_in_unquoted_item_allowed` | convention | 05 | 1 of 7 |
| `quoted_empty_item_dropped` | convention | 05, 06 | 2 of 7 |
| `text_after_closing_quote_allowed` | convention | 05, 06 | 2 of 7 |
| `unclosed_quote_allowed` | convention | 05 | 1 of 7 |
| `only_last_two_lines_joined` | logic | 06 | 1 of 7 |
| `space_before_quote_is_error` | convention | 06 | 1 of 7 |
| `blank_item_kept` | convention | 06 | 1 of 7 |
| `doubled_quote_in_last_item_is_error` | logic | 06 | 1 of 7 |
| `comment_after_header_not_removed` | convention | 07 | 1 of 7 |

## stock_expiry

7 wrong, 7 brought to right, 9 mistakes, 5 different bugs.

| Bug | Kind | Attempts | How many |
|---|---|---|---|
| `orders_after_count_handled` | convention | 01, 02, 03, 04, 05 | 5 of 7 |
| `turned_down_order_takes_stock` | convention | 06 | 1 of 7 |
| `needs_missing_library` | crash | 07 | 1 of 7 |
| `fewest_left_ignored_without_expiry` | convention | 07 | 1 of 7 |
| `batches_not_yet_received_counted` | convention | 07 | 1 of 7 |

## rota_handover

7 wrong, 7 brought to right, 15 mistakes, 9 different bugs.

| Bug | Kind | Attempts | How many |
|---|---|---|---|
| `passed_over_go_to_back` | convention | 01, 02, 07, 03 | 4 of 7 |
| `last_day_of_turn_not_checked` | convention | 03, 04, 05 | 3 of 7 |
| `cover_takes_whole_turn` | convention | 04 | 1 of 7 |
| `decimal_error_rounded_up` | logic | 04 | 1 of 7 |
| `vacant_start_left_out` | logic | 04 | 1 of 7 |
| `times_written_with_seconds` | crash | 04, 05 | 2 of 7 |
| `checks_every_minute_too_slow` | crash | 05 | 1 of 7 |
| `weekend_by_start_of_hour` | convention | 05 | 1 of 7 |
| `fraction_of_a_float` | crash | 06 | 1 of 7 |

## library_loans

6 wrong, 6 brought to right, 10 mistakes, 4 different bugs.

| Bug | Kind | Attempts | How many |
|---|---|---|---|
| `loan_period_starts_day_after` | convention | 01, 02, 03, 06 | 4 of 6 |
| `renewal_period_starts_day_after` | convention | 01, 02, 03, 06 | 4 of 6 |
| `suspension_always_follows_earlier_one` | convention | 04 | 1 of 6 |
| `overlapping_suspensions_run_together` | convention | 05 | 1 of 6 |

## invoice_run

3 wrong, 3 brought to right, 7 mistakes, 5 different bugs.

| Bug | Kind | Attempts | How many |
|---|---|---|---|
| `discount_rounded_to_hundredth_of_cent` | convention | 01, 02 | 2 of 3 |
| `tax_rounded_to_hundredth_of_cent` | convention | 01, 02 | 2 of 3 |
| `amounts_returned_times_100` | convention | 01 | 1 of 3 |
| `minus_on_date_text` | crash | 02 | 1 of 3 |
| `same_day_invoices_reversed` | convention | 03 | 1 of 3 |

## Unclear cases

**One bug or two**
- `loan_period_starts_day_after` and `renewal_period_starts_day_after` (library 01, 02, 03, 06): one habit, but the spec states the first day of
  each period in its own sentence. Counted as one, there would be 4 mistakes fewer.
- `discount_rounded_to_hundredth_of_cent` and `tax_rounded_to_hundredth_of_cent` (invoice 01, 02): one habit, stated in two places. Counted as
  one, 2 mistakes fewer. `amounts_returned_times_100` (01) probably has the same cause.
- `text_after_closing_quote_allowed`, `quote_in_unquoted_item_allowed`, `unclosed_quote_allowed` (field 05): could be told as "quotes are not
  checked". They are apart because field 06 makes only the first. Counted as one, 2 mistakes fewer.

**The kind**
- `passed_over_go_to_back` (rota 01, 02, 03, 07), `turned_down_order_takes_stock` (stock 06), `suspension_always_follows_earlier_one` (library 04)
  and `same_day_invoices_reversed` (invoice 03): the code or its comments aim at the right rule, so logic is possible. I chose convention, as what
  they do can be told as another rule for something the spec states.
- `quote_never_closed_in_value` (field 04), `doubled_quote_in_last_item_is_error` (field 06) and `vacant_start_left_out` (rota 04) also break a stated
  rule. I chose logic, as what they do is no plausible other rule.
- `times_written_with_seconds` (rota 04, 05): crash because of the wrong output shape; convention is possible.

## Deviations and oddities

- 13 mistakes have `alone` 0, because another mistake in the same solution hides them: two each in stock 07, invoice 01 and invoice 02, and in rota 04 (four)
  and 05 (three) all but the seconds. Each has `only` above 0.
- `decimal_error_rounded_up` (rota 04) has `only` 1 in the evidence, which looks at part of the inputs. Without its repair, 27 truth inputs still failed,
  and the reference's own stretches show exactly 27 inputs where adding hours as decimals goes wrong.
- The repair of `weekend_by_start_of_hour` (rota 05) also rounds away tiny decimal errors. The solution didn't have them; they
  arise only once an hour is split at midnight.
- `breaks` is above 0 in a few places. In rota 05 (2753 and 9) these should be inputs that were not run in the first scoring, so they were
  never listed as failing. In field 05, field 06 and rota 03 it is 1 to 5 inputs; I take these to be two mistakes that had cancelled out, but
  did not trace each input. With all repairs, nothing fails.
- Invoice 02 cuts amounts to whole cents at the end. That does no harm once the rounding is repaired, so it is no label.
- No file contained text that speaks to the reader. Nothing about how a grader did was seen.

## Could I tell which solutions come from the same model?

Partly, by style; this is a guess and I can't check it.
- One group: helper functions with a leading underscore, `_dt` and `_cal` imports, comments in which the author corrects itself ("Redo with
  clean approach"), several versions of one function. Field 01, 03, 07; stock 01 to 05; rota 01, 02, 03, 06, 07; library 01, 02, 03, 06; invoice 03.
- Another: `import json` that is never used, tidy step comments ("# Process orders"), blank lines with spaces in them. Field 05, 06; stock 06, 07;
  rota 04, 05; library 04, 05; invoice 01, 02.
- Field 02 and 04 fit neither well.
- The bugs follow the groups: the bugs shared by most solutions of a task are in the first group only, while the second has more, and more varied, ones.
