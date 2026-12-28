# Report: compare each saved answer with a second one

## For the user

- The comparison script is built and tested on our own hand-written solutions. It has not run on any AI answer, and I compared none.
- On the hand-written solutions it works as it should: no two right solutions were ever called different (144 pairs, 40 seeds, 200 inputs each), and for
  the 212 solutions that the hardened tests had judged before on these seeds, it gives exactly the same judgements.
- The full run on the 720 saved answers should take about half an hour to an hour, plus possibly several hours for a few answers that keep running out of time. It can be stopped and continued.
- Nothing needs a decision from you.

## What was built

`convgate/second_answer.py` and `tests/test_second_answer.py`. No other file is changed.

    .venv/Scripts/python.exe -m convgate.second_answer collect --jobs 6
    .venv/Scripts/python.exe -m convgate.second_answer table

`collect` also takes task names, and `--redo "<task> <model> <answer>"` to run an answer again. `--trial` uses the hand-written solutions instead, dealt out to
three pretended models, with lines in `data/`. Never run two collects for the same task at once: they would overwrite each other's lines.

## Decisions

- **Normal form for `window_top`:** the totals in order, plus the pairs above the cut, or all pairs if the list isn't full. A test against all sets of totals of a small case shows
  it is exact. It uses only `k` from the input. So a wrong key tied at the cut counts as the same as a right one: telling them apart would mean solving the task.
- **`daily_z`:** values are kept. Two are the same if the ranges of exact values that would accept them overlap, in exact fractions near the border.
- **An output of a shape that is never right** is the same only as an identical one (for `window_top`, window by window).
- **Digests** have 36 bits. A chance match is about 1 in 70 billion per comparison.
- **"Detected"** is the plan's interval rule. The words "and fragile" are added if the interval and the sign flip (p < 0.05) disagree, or if the result is no longer detected without
  `shift_pay`, without `room_bookings`, or without both.
- **"How often they agree"** ignores the three examples. The misses in the other tables include them.
- **The saved scores are compared for every answer that has one**, so also for Haiku 4.5's right answers. That is stricter than the brief.
- **The table also stops** if the examples reject an answer that the truth check calls right. It lists right answers with an error or a hardened rejection, because the main models' right answers have no saved scores to compare with.
- A slow start and a rejection by the examples are tried once more. A Docker failure leaves the answer without a line; the rest goes on.

## Tests

`tests/test_second_answer.py`: 27 pass, in 22 s. The full suite was not run, as the brief says.
The trial has 424 hand-written solutions in all 24 tasks, and gives a full table. It was run twice, before and after the review's fixes.

## Time estimate

The guess is confirmed for answers of normal speed. 424 hand-written solutions took 691 s with 6 processes (8,000 inputs each, 24 tasks one after another), about 10 process-seconds
each. That gives **about 20 minutes for 720**, without Docker.

- Docker's cost per input and per start was not measured, as the brief asked for the local route. I allow half an hour to an hour in all.
- In the saved scores, 7 answers ran out of time on the hardened grader's inputs or the other graders' (5 in `room_bookings`, 2 in `port_rules`). By the runner's limits (5 s each, 5 per run, 40 seeds, second tries)
  I work out up to one to two hours for each. Together that is possibly several hours, even side by side.
- The set C script notes `room_bookings` answers that take a second per input. If one never exceeds 5 s, its 8,000 inputs take over two hours.

Lines take about 1 MB per `daily_z` answer and 49 kB for any other: about 65 MB for 720 at most, 31 MB of it in one file. Decide before committing whether they belong in the repo.

## Review

One fresh reviewer recomputed the table's rates, section 3, all nine model pairings and the main difference with their own code: all matched. It read the version before the fixes below; the fixes have only my tests.

| Finding | What was done |
|---|---|
| Medium: a right answer hit by a slow PC would raise the false alarms unseen | Accepted: second tries, error reasons saved, a stop, and a list in the table |
| Low to medium: a bad line could only be deleted by hand | Accepted: `--redo` |
| Low: five deliberate faults in the report passed the tests | Accepted: one test with every table worked out by hand, and one for the fragility wording |
| Low: the `window_top` rule ignores the input | Kept, and stated above. The reviewer found it didn't change the trial's misses |
| Low: Haiku 4.5 had no rows for the hardened tests | Accepted: added for all three models |
| Taste: "pairs" are ordered | The table now says that a pair is one candidate with one checker |
| Taste: the table doesn't say how big a difference could be missed | Not changed: the interval shows it, and the final report has to say it |

## Doubts

- **`1` and `1.0` count as the same**, as the brief says, but many specs refuse `1.0`. An answer that is wrong only for that would count as missed even by a right checker. The table lists how many answers per
  task wrote a whole number as `1.0`; if there are some outside `shift_pay` and `cohort_retention`, which allow it, look at them first.
- Answers close to 5 s per input depend on how busy the PC is. Keep it quiet during the run.
- If a wrong answer's places differ from the saved ones for another reason than time, the table stops, and someone has to find out why.
