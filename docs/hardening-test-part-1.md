# Hardening test, part 1: equal numbers of new inputs

2026-12-25. The question and method were fixed in `hardening-test-plan.md` before any score. `python -m convgate.equal_inputs table` prints the
numbers.

In the first study, targeted (inputs written after seeing made-up bugs) had only about 5 new inputs among its first 20; the rest were changed
copies. Here every input is new, as for edge (inputs written from the spec alone). Both are judged by the right answer.

**How often a mistake gets through. Lower is better.**

| | 5 inputs | 20 | 50 | 200 |
|---|---|---|---|---|
| The model's mistakes on their own: edge | 19.2% | 6.3% | 2.5% | 0.5% |
| The same: targeted, all inputs new | 12.4% | 5.0% | 3.1% | 1.7% |
| **Difference in points** | **-6.8 (-9.8 to -4.1)** | -1.3 (-4.1 to +0.9) | +0.6 (-2.1 to +2.9) | +1.2 (-0.5 to +2.9) |
| Made-up bugs, set B: edge | 16.6% | 4.2% | 0.9% | 0 |
| The same: targeted, all inputs new | 12.1% | 3.5% | 0.9% | under 0.1% |
| **Difference in points** | **-4.4 (-7.6 to -1.6)** | -0.6 (-2.4 to +1.0) | +0.1 (-0.8 to +1.0) | 0.0 (0.0 to +0.1) |

## What it says

- **At 20 inputs, the size fixed for reporting, no difference was detected.** So the first study's finding holds in a fairer comparison. Its lean
  towards edge (2.1 points on the model's mistakes, 2.6 on set B) came from the changed copies: it is gone here.
- **At 5 inputs, targeted lets clearly fewer mistakes through,** on both sets. With few inputs, its inputs are worth more each.
- **That gain can't be put down to seeing the bugs.** Targeted inputs are also longer than edge inputs in 19 of 24 tasks (measured after the
  scores). The edge authors were told to keep inputs small, and the hardeners had rounds of feedback. Any of these could explain it.
- **The changed copies cost something.** With them, targeted lets 3.5 points more of the model's mistakes through at 20 inputs, and 3.2 more
  of set B. That is only for a grader that knows the right answer and has no use for the copies; properties need them.

## Checks

- The script gave the old places again for all 86 solutions of set B that the examples let through, and 35 of the 341 for the model's
  mistakes, with two graders each.
- The rates at 20 inputs were worked out a second time by separate code and agree. No rejection came from a time limit or a crash of the runner.
- The two sizes with a clear difference are among eight comparisons, all descriptive.
- The planner knew the first study's scores when writing the plan.
