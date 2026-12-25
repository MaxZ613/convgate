# Brief s3c: the made-up bugs, sets A and B

Model: Opus. Six builders: three write set A, three write set B, eight tasks each. Budget: 90 minutes wall clock each.
Read `CLAUDE.md` and `docs/rules.md` sections 1, 2 and 4 first.

**Starts only after** the edge inputs and the right solutions are committed.

**Nobody opens or searches** `docs/pilot-result.md`, `docs/pilot.md`, `tools/pilot_repairs.py`, any `attempts` folder, `data/`
from another set, `edge_inputs.py`, or the git history of these. Authors of A don't look at `wrong/b/`, authors of B not at
`wrong/a/`. List files by name inside one task's folder at most. If you see something by accident, say so.

**The scratchpad is shared by all builders.** Make your own subfolder in it, use only that, and don't list the folder
itself: it holds files about the pilot.

**For all:** no downloads, network, paid calls or new dependencies. Don't commit, push or switch branches. Change nothing
but your own files. Keep each command under about a minute; run independent ones side by side, at most 2 at a time.

## What to write

`docs/kinds/split.json` says which kinds of your task belong to your set, and `docs/kinds/<task>.md` says what each means. For
**every** kind of your set write one wrong solution: `tasks/<task>/wrong/a/<kind>.py` (or `b`), the kind's name in lower case
with underscores.

- It breaks that one rule and no other. Where the list gives several ways ("or"), choose the one a programmer who read the
  spec quickly would most likely write, before seeing how often it fails.
- It is a whole solution that reads like honest work, not a right one with an obvious patch. No comment or name in it gives
  the mistake away, except the first line, a docstring: `"""Wrong: <what it does, in one sentence>."""`.
- Start from the right solutions in `correct/tuning/`, using each about equally often. Don't open `correct/kept/`.
- It never crashes, hangs or returns something of the wrong shape.

## How to check

`.venv/Scripts/python.exe -m convgate <task> wrong/a` (or `wrong/b`) gives the truth verdict of each of your bugs, and
puts their first failures in `data/<task>_truth_failures.json`. It also says what the naive and the random grader say. Every
made-up bug must be wrong on truth, by at least one input whose output you have read and found to be caused by this rule.

- Wrong on none: try another way of the same kind once. If that is not wrong either, delete it and list it as thrown out.
- **Don't choose or change a bug by what the graders say.** Report their verdicts, nothing more.
- Your bug may also fail inputs through a knock-on effect of the same rule. It may not break a second rule.

## Report

`docs/briefs/s3c-<a|b>-<number>-report.md`: a "For the user" box, then one table per task: kind, the way chosen, truth inputs
failed of 3,000, naive and random verdict. Then what was thrown out and why, deviations, open questions.

**Done when** every kind of your set has a bug that is wrong on truth, or is listed as thrown out.

## Tasks, the same for A and B

- 1: window_top, utc_days, daily_z, invoice_run, loan_schedule, shift_pay, cohort_retention, sensor_rollup
- 2: season_table, bus_timetable, field_parser, rating_update, uptime_report, survey_scale, version_pick, stock_expiry
- 3: port_rules, click_sessions, trailing_stats, room_bookings, irrigation_plan, library_loans, rota_handover, grade_book
