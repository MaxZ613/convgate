# Brief s3a: fifteen new tasks

Model: Opus. Five builders, three tasks each. Budget: 90 minutes wall clock per builder. Read `CLAUDE.md`, `docs/rules.md`
sections 1 to 3, `docs/briefs/s2-task-common.md` and `docs/briefs/s2b-harder-tasks.md`, with `tasks/sensor_rollup/` as the
pattern.

**Don't open** `docs/pilot-result.md`, `tools/pilot_repairs.py` or any `attempts` folder, and don't search through them. You
write random inputs, which are part of a grader, and authors of graders may not know what models got wrong.

## The same as in s2b

What makes a task hard and what must not, the files to build per task, 3,000 truth inputs with **every rule deciding at
least 60**, the cold reader test, "done when" and "not yours" all apply as written there.

## Different from s2b

- You choose the rules. The lines below give only the subject and a few things it could cover.
- Rules should be of many kinds across your three tasks: ends of ranges, order and ties, what is counted, what happens
  first, missing values, calendars, rounding. Don't use the same special rule in two tasks.
- Money appears in none of these tasks. Use counts, times, points or lengths.
- Per task, add `docs/kinds/<task>.md`: a table of the kinds of mistake a solver could make, one row per kind, from the spec
  alone: a short name, the rule it breaks, one sentence. 8 to 14 kinds. Two kinds never break the same rule in the same way.
  Don't say which are likely. Later, whole kinds are assigned at random to two sets of made-up bugs.
- The report is `docs/briefs/s3a-<letter>-report.md`.

## The tasks

- **A** `library_loans`: due dates, closed days, renewals, days overdue. `rota_handover`: an on-call rota with handover
  times, swaps and days off. `grade_book`: weighted marks, dropped marks, excused against missing work, grade limits.
- **B** `stock_expiry`: stock in batches with expiry dates, which batch goes first, stock counts at a cut-off.
  `port_rules`: ordered rules over number ranges, which rule wins, merging the ranges that result. `click_sessions`:
  splitting events into sessions by gaps and other limits.
- **C** `uptime_report`: overlapping outages, planned maintenance, availability per period. `survey_scale`: scores from
  answers with reversed items, missing answers, sample variance stated exactly. `version_pick`: ordering versions and
  picking one within limits, by rules the spec states itself.
- **D** `bus_timetable`: a service day that runs past midnight, calendars with exceptions, next departures. `field_parser`:
  a small text format with quoting, comments, trimming and repeated keys. `rating_update`: player ratings updated per
  period, with new players and inactive ones.
- **E** `trailing_stats`: statistics over a trailing window of irregular times, minimum counts, ranks with ties.
  `room_bookings`: repeating bookings with exceptions, clashes and priorities. `irrigation_plan`: watering zones by
  schedule, rain delays, skipped days, limits on running at once.
