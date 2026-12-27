# Hardening test: a second set of 48 authors, and both sets together

2026-12-26. Part 2 (`hardening-test-part-2.md`) left the answer open by several points, with one author per task and grader. So 48 new authors did the
same work again: for each of the 24 tasks, one wrote property checks after seeing made-up bugs (set A), and one without. The main result, how to read it and
that there is no third set were fixed in `hardening-test-plan.md` before any of them started, but after the first set's scores were seen.
`python -m convgate.again table` prints the numbers.

## Result

**How often one of the model's single mistakes gets through. Lower is better.** Each task's rate is the average over its two authors. All graders of a task run
on inputs from the same generator, plus their own changed copies.

| Both sets together | 5 inputs | 20 | 50 | 200 |
|---|---|---|---|---|
| Checks written with bugs | 31.3% | 17.7% | 10.6% | 5.8% |
| Checks written without bugs | 26.1% | 14.7% | 9.1% | 5.2% |
| **With minus without, in points** | +5.2 (+1.9 to +9.1) | **+3.0 (-0.1 to +6.4), the main result** | +1.5 (-1.5 to +4.7) | +0.6 (-2.2 to +3.4) |

| With minus without, 20 inputs | First set | Second set | Both |
|---|---|---|---|
| The model's mistakes on their own (192 in 22 tasks) | +3.4 (-0.9 to +8.6) | +2.6 (-0.2 to +5.6) | **+3.0 (-0.1 to +6.4)** |
| Made-up bugs, set B (164 in 24 tasks) | +0.8 (-3.7 to +5.0) | +2.5 (-0.8 to +5.6) | +1.7 (-1.3 to +4.5) |
| Made-up bugs, set A, which half the authors saw | +2.4 (-0.8 to +6.1) | +1.6 (-1.2 to +4.7) | +2.0 (-0.5 to +4.8) |

In brackets: 95% intervals from resampling tasks. Chance differences between authors are part of them, but can't be told apart from differences between tasks.

## What it says

- **By the rule fixed in advance: no difference detected.** The second set alone points the same way as the first, but the interval of the average still includes
  0, just barely.
- **At 20 inputs, a benefit from seeing the bugs of more than a fraction of a point is unlikely on the model's mistakes.** The interval reaches only 0.1 points in
  favour of seeing them; the first set alone left room for 0.9. At 50 and 200 inputs, a benefit of 1 to 2 points is still possible.
- **There are signs that seeing the bugs made the checks slightly worse, but not enough to claim it.** The lean is the same in both sets. At 5 inputs, where the interval
  excludes 0 in both sets, and with the checks as their authors wrote them (below), it is clearer. But these weren't the comparison fixed in
  advance, and there are many of them.
- **The difference is smaller with more inputs.** At 200 it is +0.6 (-2.2 to +3.4), and the two sets point in opposite directions (+2.0 and -0.7).
- **On the very bugs they had seen, the second set's authors did better at 200 inputs:** 1.6% of set A got through against 3.2% (-1.6, -3.2 to -0.3). As written, before the
  review, it was 0.4% against 1.4% (-1.0, -2.5 to 0.0). With both sets together it isn't detected (-0.7, -2.4 to +0.7), and it is one of many comparisons.
- **A few tasks carry much of it.** The checks written with bugs did worse in 13 tasks, better in 5 and the same in 4. `stock_expiry` (+25 points) and `room_bookings` (+19) lean one way in both sets, and `port_rules` (-9) and `shift_pay`
  (-8) the other. Without `stock_expiry` the main result is +1.9 (-0.7 to +4.7), without `room_bookings` as well it is +1.1 (-1.2 to +3.3), and without `port_rules` it is +3.6 (+0.6 to +7.0). This was looked up after
  the scores were seen.

## The checks as their authors wrote them

The blind review struck checks that work out the answer: this time 12 of 817 written with bugs and 28 of 825 written without, some of them only in part. That changed 7 and
11 graders. These were also scored as written, as planned beforehand. It is descriptive.

| With minus without, 20 inputs, before the review | First set | Second set | Both |
|---|---|---|---|
| The model's mistakes on their own | +4.2 (-0.1 to +9.1) | +3.4 (+0.7 to +6.2) | +3.8 (+0.8 to +7.0) |
| Set B | +0.6 (-3.7 to +4.5) | +5.2 (+3.1 to +7.5) | +2.9 (+0.4 to +5.1) |
| Set A | +1.9 (-1.3 to +5.4) | +2.2 (-0.5 to +5.0) | +2.1 (-0.5 to +4.7) |

- **The review didn't hide a benefit** in the second set either. If anything it took away part of a disadvantage, as it struck more from the checks written without bugs.
- These versions hold some checks that the rules don't allow, so they don't replace the main result.

## Also reported

- **Right solutions rejected:** none of 95 (48 kept aside, 47 from the model), by any grader of the second set on any seed, before or after the review.
- **Rounds:** all 24 authors with bugs caught all of set A in their first round (at 200 inputs from their own generator). The authors without bugs took 27 rounds of rereading in all. So "seeing the
  bugs" here means having them to study, with next to no cycles of feedback.
- **New inputs:** of the first 20, 4.5 are new for the checks written with bugs and 4.8 for those without (4.8 for both in the first set). The rest are changed
  copies. That small gap may add a little to the difference. This was worked out after the scores were seen.

## Limits

The limits of part 2 hold here too: the authors without bugs were asked to work carefully from the spec, all authors are one model, and the mistakes come from one older
model. And the second set was decided on after the first set's result was seen. That is why the rule asked for more than an interval that excludes 0.

## Changes along the way

- The authors were to run at 3 AM, but the session stood still until 11 AM. They ran from 11:12 AM, six at a time in place of ten.
- None was replaced, and nobody had to repair a grader.

## Checks

- The main numbers, at all four sizes and on all three sets of bugs, were worked out a second time by separate code and agree.
- With the first set's rows in place of the second's, the new script gave the numbers of part 2 again.
- All 1,549 tests pass. No rejection came from a time limit or a crash of the runner.
