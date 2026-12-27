# Made-up bugs as a gauge, and mistakes stacked up

*2026-12-26. Exploratory: the method was fixed beforehand in [gauge-plan.md](gauge-plan.md), but the averages were already known. No new
solutions, graders or calls to a model. A fresh AI reviewer recomputed the main numbers with its own code and got the same.*

## In short

1. **A handful of made-up bugs ranks graders and tasks better than chance, but doesn't give a rate to trust.** Where more made-up bugs pass, more
   of the model's single mistakes tend to pass (rank correlation 0.53, interval 0.27 to 0.73). Of two graders for the same task, made-up bugs
   point to the better one in 78 of 102 pairs (76%, 66% to 86%).
2. **Part of that is lucky guessing.** 25 of the 192 real mistakes are the same as a made-up bug. Without them on either side the
   correlation is 0.43 (0.14 to 0.64), and the better grader is picked 64% of the time (52% to 75%).
3. **It can badly misjudge a single task.** For `port_rules`, 1.4% of made-up bugs pass the hardened grader but 21.2% of the real mistakes do.
4. **Each further mistake makes a solution much easier to catch.** At 20 inputs the hardened grader passes 19.0% of copies with one mistake, 3.6%
   with two and 0.5% with three. Two mistakes get through about as often as two independent chances would (19.0% of 19.0% is 3.6%).

*What it means:* seeing made-up bugs gave no gain we could detect in *writing* a grader, but they are of some use for *comparing* finished ones.
And if better models leave fewer mistakes in each wrong solution, the same tests would pass more of their wrong solutions. We haven't shown that they do.

## Part 1: the gauge

For each of 22 tasks, the gauge is the share of 5 to 7 made-up bugs (set B) that pass a grader, and the truth is the share of the model's convention
mistakes that pass, each on its own. 20 inputs.

| Rank correlation over tasks | |
|---|---|
| random | 0.54 (0.10 to 0.83) |
| edge | 0.49 (0.06 to 0.80) |
| targeted | 0.50 (0.08 to 0.79) |
| hardened | 0.60 (0.20 to 0.85) |
| **mean of the four** | **0.53 (0.27 to 0.73)** |

The four share their tasks and bugs, so they are not four confirmations. The other sizes give 0.54 to 0.71, and 68% to 71% of pairs.

**Which of two graders is better.** Each task has four property graders by different authors. Of 132 pairs, 102 differ in both gauge and
truth, and 6 more differ in truth only. With each task counted equally it is also 76% (67% to 86%). Where both authors saw bugs, or neither did, the gauge is right
in 23 of 33 pairs, and in 55 of 69 where one did.

**How far off.** For the hardened grader the gauge misses the truth by 9.7 points on average. Guessing every task at the mean of the others misses by
14.4. The mean truth is about 17%, so 9.7 points is a lot.

**The same mistakes left out.** A reviewer compared the descriptions and listed the pairs that are the same mistake, and those that nearly are
(`gauge-same-mistakes.json`). It is one AI reader's judgement, made with the scores in view, and one pair in `loan_schedule` is debatable.

| Left out | Correlation, mean of four | Hardened alone | Better grader picked |
|---|---|---|---|
| nothing | 0.53 (0.27 to 0.73) | 0.60 (0.20 to 0.85) | 76% (66% to 86%) |
| the same, both sides | 0.43 (0.14 to 0.64) | 0.40 (0.02 to 0.68) | 64% (52% to 75%) |
| the same or nearly, both sides | 0.34 (0.07 to 0.59) | 0.20 (-0.21 to 0.55) | 64% (52% to 76%) |
| the same or nearly, made-up side only | 0.27 (-0.01 to 0.53) | 0.17 (-0.28 to 0.56) | 71% (62% to 81%) |

So the gauge is weaker for mistakes nobody thought of, and for the hardened grader alone we can't tell whether anything is left. Leaving bugs out also makes
the gauge noisier; the reviewer found that this explains only a small part of the drop.

**Would real mistakes be a better gauge?** We can't tell. Half of a task's real mistakes predict the other half with a correlation of 0.55, and as many
made-up bugs with 0.48. The difference is +0.07 (-0.29 to +0.45).

## Part 2: stacked mistakes

100 attempts in 17 tasks have at least three convention mistakes that were scored on their own. 20 inputs, every combination of their mistakes:

| Grader | 1 mistake | 2 | 3 | 2 against 1 |
|---|---|---|---|---|
| random | 26.0% | 7.3% | 1.2% | 0.28 (0.18 to 0.35) |
| edge | 7.7% | 1.0% | 0.0% | 0.13 (0.03 to 0.22) |
| targeted | 10.3% | 0.7% | 0.0% | 0.07 (0.03 to 0.10) |
| hardened | 19.0% | 3.6% | 0.5% | 0.19 (0.13 to 0.24) |

By the rule in the plan the fall is steep for all four. Some mistakes already fail the three examples, which makes it steeper. Counting only mistakes that get past
the examples, the hardened grader passes 33.1%, 10.1% and 2.6%, a ratio of 0.30 (0.20 to 0.39). For `random` the ratio is then 0.41 (0.29 to 0.51), no longer
clearly steep.

**How this was worked out.** Nothing was run again. A stacked solution counts as caught at the first input that catches one of its mistakes. Over all 113 whole
solutions that can check this, under 0.1% of the verdicts differ, but most of those are rejected at once. The real test is 21 solutions in 8 tasks
with two or more mistakes that get past the examples. There the hardened grader was predicted to pass on 13 of 840 seeds, and passes on 15. So the
shortcut fits, on little evidence.

## Limits

- 22 tasks, one older model, and one model family that wrote the specs, bugs, graders and labels. Shared habits may make made-up bugs look more
  like real ones than another author's would.
- "Three mistakes" means three taken from an attempt that often has more, not a solution that a model wrote with exactly three.
- Part 2 says nothing about *which* mistakes better models make. If theirs are harder or easier to notice, the numbers move.

## Run it again

    python -m convgate.gauge
