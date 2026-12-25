# Brief s3b: what must exist before the made-up bugs

Model: Opus. Seven builders in three separate jobs. Budget: 90 minutes wall clock each. Read `CLAUDE.md` and
`docs/rules.md` sections 1 and 2 first, then only your own job below. Paths are from the root of your worktree.

**Why three jobs:** the edge grader is the study's control. It shows how far someone gets who only reads the spec with
care. That holds only if its author knows nothing about mistakes, made up or real, and if it is committed before any
made-up bug exists.

**Nobody opens or searches** `docs/pilot-result.md`, `docs/pilot.md`, `tools/pilot_repairs.py`, any `attempts` folder,
any `wrong` folder, `data/`, or the git history of these. List files by name inside one task's folder at most, never
with a recursive listing of `tasks/`. If you see something from there by accident, say so in your report.

**For all:** no downloads, network, paid calls or new dependencies. Don't commit, push or switch branches. Don't change
specs, checks, references, truth inputs, random inputs, existing solutions or `convgate/`: a change needed there goes in
the report, with the input that shows it. Keep each command under about a minute; run independent ones side by side, at
most 3 at a time. No reviewer of your own: the planner reviews. Write `docs/briefs/s3b-<job>-report.md` with a "For the
user" box first (plain words, real numbers), then deviations, decisions, open questions.

## Job 1: edge inputs (builders `edge-1`, `edge-2`, `edge-3`)

For each task read **only** `spec.md`, `examples.json` and `random_inputs.py`. Not `check.py`, `truth/`, `correct/`,
`tests/test_<task>.py`, `docs/kinds/` or the reports in `docs/briefs/`. Write two files per task:

- `tasks/<task>/valid.py` with `problem(data)`: why the spec does not allow this input, as text, or None. It covers every
  promise the spec makes about the input: keys, types (`true` is not a number), sizes, ranges, real dates, no repeats,
  names that must exist, which date may not be before which. Write it before the generator.
- `tasks/<task>/edge_inputs.py` with `generate(rng)`: one allowed input, all choices made through `rng`.

The generator aims at the edges the spec names: values on, just before and just after each limit, equal values where
order or ties matter, empty and smallest cases, and cases where two rules meet. It is what a careful tester writes from
the spec. Rules:

- It is scored at 5, 20, 50 and 200 inputs, so one input should touch several edges, and different inputs different ones.
- Inputs stay small enough to read, with a few larger ones.
- First list the edges in the file's docstring, one short line each, then write the code. Count in 200 inputs of
  seed 1 how often each edge occurs, with a throwaway script. Every edge listed occurs in at least 5 of them.
- That count is the only tuning allowed. Don't write wrong solutions to try it on, and don't look at which rules it
  "catches".

**Done when** `.venv/Scripts/python.exe -m pytest tests/test_grader_inputs.py -q -k "<task> or <task>"` passes for your
tasks. It checks that examples, random inputs and edge inputs are all allowed, repeat exactly for a seed, and that the
right solution's answers are accepted. If an example or random input is not allowed by the spec, report it.

- `edge-1`: window_top, utc_days, daily_z, invoice_run, loan_schedule, shift_pay, cohort_retention, sensor_rollup
- `edge-2`: season_table, bus_timetable, field_parser, rating_update, uptime_report, survey_scale, version_pick, stock_expiry
- `edge-3`: port_rules, click_sessions, trailing_stats, room_bookings, irrigation_plan, library_loans, rota_handover, grade_book

## Job 2: more right solutions (builders `right-1`, `right-2`, `right-3`)

Three more solutions per task: one in `correct/tuning/`, two in `correct/kept/`. They measure whether a grader rejects
right code, so they should differ from each other the way different programmers differ: data structures, order of the
steps, one pass or several, standard library or by hand, how dates and fractions are handled.

- Read only `spec.md` and `examples.json` until your three solutions for the task are written. Not `check.py`, `truth/`,
  `docs/kinds/` or the existing solution. Then open the existing one and replace any of yours that is nearly the same.
- File names say the approach, such as `sweep_events.py`. A docstring of one line. Nothing that prints or needs files.
- Then `.venv/Scripts/python.exe -m convgate <task>`: each must be right on all 3,000 truth inputs and pass both graders.
  If one is wrong, read the first failures and the spec again. Say in the report whether it was a slip of yours or a
  sentence in the spec that can be read in two ways, and quote that sentence. Never fix a slip by copying the reference.
- Also run `tests/test_<task>.py` once per task at the end.

**Done when** every task has 2 tuning and 2 kept solutions, all right on truth and passed by both graders.

- `right-1`: invoice_run, loan_schedule, shift_pay, cohort_retention, sensor_rollup, season_table, bus_timetable
- `right-2`: field_parser, rating_update, uptime_report, survey_scale, version_pick, stock_expiry, port_rules
- `right-3`: click_sessions, trailing_stats, room_bookings, irrigation_plan, library_loans, rota_handover, grade_book

## Job 3: kinds of mistake for the older tasks (builder `kinds`)

For window_top, utc_days, daily_z, invoice_run, loan_schedule, shift_pay, cohort_retention, sensor_rollup and season_table
write `docs/kinds/<task>.md`. Read **only** each task's `spec.md`, and `docs/kinds/room_bookings.md` for the form.

- One row per kind of mistake a solver could make, from the spec alone: a short name, the rule it breaks, one sentence.
  8 to 14 kinds; the three smallest tasks (the first three) may have fewer, at least 5.
- Two kinds never break the same rule in the same way. Cover every rule of the spec. Don't say which are likely.
- Every kind must be able to change an answer on some allowed input. Give one such input in words in the report.

Later, whole kinds are assigned at random to two sets of made-up bugs.
