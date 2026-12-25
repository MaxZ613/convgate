# Brief s2b: six harder tasks for pilot round 2

Model: Opus. Three builders, two tasks each (A, B, C below). Budget: 75 minutes wall clock per builder. Read `CLAUDE.md`,
`docs/rules.md`, `docs/briefs/s2-task-common.md`, and `tasks/daily_z/` as the pattern.

**Seen:** in round 1, two current models solved three short tasks with 60 of 60 right.
**Guess:** they slip more when a longer spec holds many rules, some against habit, that affect each other.

## What makes these tasks hard, and what must not

- 8 to 10 rules per spec, each stated exactly once, plainly, where a reader of a real document would expect it.
- At least 3 rules go against common habit or a library's default. At least 2 pairs of rules affect each other, so a slip in
  one shows only in certain inputs.
- The spec reads like a page from a real product's documentation, about 60 to 110 lines. No warnings, no "note that", no
  bold on the unusual rules, and no worked example.
- **Never hard because it is unclear.** Two careful readers must get the same answer for every allowed input. If a case
  can't be settled by a sentence of the spec, add the sentence or rule the case out in the input section.
- The code to write stays under about 120 lines. The difficulty is in the rules, not in algorithms or speed.
- Money and other exact quantities are integers in the input and output. If a result has to be a fraction, state how it
  is rounded, exactly. No float tolerance.
- State the limits sentence exactly as the other specs do (`tests/test_tasks.py` checks it).

## What to build now, per task

`spec.md`, then `random_inputs.py` (plain ranges, not tuned, before anything else is written), `examples.json` (3 natural
ones), `check.py`, `truth/inputs.py`, `truth/second_reference.py`, one right solution in `correct/tuning/`, and
`tests/test_<task>.py`. The second reference uses a different method and shares no code. Truth inputs aim at every rule and
at every pair of rules that affect each other; a test shows how many of the 3,000 inputs each rule decides, by turning that
rule off or to its habitual version in a copy of the reference. **Every rule must decide at least 60 truth inputs.**

Not now: smoke mistakes, more correct solutions, `boundaries.py`. They come only for tasks we keep.

## The tasks

The bullets are what the rules must cover. Work out the exact wording and any detail left open.

**A1 `invoice_run`.** Invoices with lines (quantity, unit price in cents, tax class), customers with discounts. Discount before
tax; rounding per line, half to even, for discounts, but half away from zero for tax on the sum per tax class; quantity tiers
whose upper bound is included; credit lines with negative quantity that never earn a tier; a minimum charge that applies
before tax and not to pure credit invoices; output order.

**A2 `loan_schedule`.** Payment dates and interest for a loan. Due dates counted from the first date and clamped to the month's
end each time, not from the last clamped date; weekends and given holidays move to the next working day unless that is in
another month, then backwards; interest days on a 30/360 basis with its end-of-month rules spelled out, counted between
unmoved dates; interest rounded half to even; the last payment takes up what rounding left; extra payments on a due date
count before that day's interest or after it, as you state.

**B1 `shift_pay`.** Shifts as local times with a fixed site offset, some across midnight. Work split at local midnight; weeks start on
Sunday; an unpaid break only if a shift is longer than, not equal to, a limit, and where it is taken from; night time from
22:00 to 06:00 with the start included and the end not; overtime over a weekly limit, filled in time order; night and
overtime extras that don't add up but take the higher; pay rounded once per week, with the rule stated.

**B2 `cohort_retention`.** Users and events with offsets. A user's cohort is the Sunday-started week of their first qualifying
event in the user's own offset; day N counted in elapsed 24-hour periods, not calendar days; the first event itself doesn't
count as a return; users not observed long enough are left out of the denominator, day by day; excluded event types that
still end observation; results as counts plus basis points rounded down; empty cohorts between the first and last are listed.

**C1 `sensor_rollup`.** Readings to fixed intervals, open at the start and closed at the end, labelled by their end. Late duplicates
of the same sensor time: the one received last wins, and equal receipt times have a stated tie rule; flagged readings are
dropped before or after that, as you state; a gap filled from the previous interval at most a given number of times in a row,
and filled values don't count in the statistics; median as the lower middle value; a percentile by nearest rank; an alarm
that starts at or above one limit and ends only strictly below another.

**C2 `season_table`.** Results to a league table. Points by placing, with tied placings sharing the average, rounded down; only the
best N results count, and which are dropped on ties; results from before a cut-off (included) count half, rounded up;
disqualified results take a place in N with 0 points; ranks as 1, 2, 2, 4; tie-breaks in a stated order, one of which looks
at dropped results too; players under a minimum number of starts listed last without a rank.

## Done when

- The two references agree on all 3,000 truth inputs; the right solution passes truth and both graders; every rule decides at
  least 60 truth inputs; the task's tests and `tests/test_tasks.py` pass; the table takes under 60 seconds.
- **A cold reader test:** one fresh read-only reviewer per task gets `spec.md` and nothing else, writes a solution from it into
  the scratch folder you name, and lists every sentence they had to interpret. You run it as hand-written trusted code
  against truth. Every disagreement is settled by reading the spec: if the spec allowed their reading, the spec changes. Report
  what they got wrong and whose fault it was.
- `docs/briefs/s2b-<a, b or c>-report.md` exists in the shape of the earlier reports.

**Not yours:** everything outside your two task folders, their tests and your report. No downloads, model calls through an API
or new dependencies. Don't commit, push or switch branches. Stay inside your worktree and your scratch folder.
