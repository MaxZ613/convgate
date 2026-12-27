# Hardening test, part 2: property checks written with and without seeing made-up bugs

2026-12-25. The question, the main result and how to read it were fixed in `hardening-test-plan.md` before any score.
`python -m convgate.two table` prints the numbers. A second set of 48 authors followed: see `hardening-test-second-set.md`.

For each of the 24 tasks, two fresh Claude authors wrote property checks (facts that must hold, such as "the totals must add up", without
knowing the right answer). One author saw set A, a list of made-up bugs, and got feedback on which of them still got through. The other had
the same brief and files but no bugs, and reread its work against the spec instead. That makes 48 authors, one per grader.

**In the main comparison, both graders of a task run on inputs from the same generator,** written earlier from the spec alone, plus their own changed copies.
So mainly the properties differ.

## Result

**How often a mistake gets through. Lower is better.**

| | 5 inputs | 20 | 50 | 200 |
|---|---|---|---|---|
| The model's mistakes on their own: properties written with bugs | 31.2% | 18.2% | 11.1% | 7.0% |
| The same: written without bugs | 25.7% | 14.8% | 8.8% | 5.0% |
| **With minus without, in points** | +5.6 (+0.5 to +11.5) | **+3.4 (-0.9 to +8.6), the main result** | +2.3 (-2.1 to +7.2) | +2.0 (-2.3 to +6.7) |
| Made-up bugs, set B: written with bugs | 28.6% | 15.6% | 10.1% | 5.1% |
| The same: written without bugs | 27.1% | 14.8% | 8.8% | 3.7% |
| **With minus without, in points** | +1.5 (-3.0 to +6.3) | +0.8 (-3.7 to +5.0) | +1.3 (-2.3 to +4.9) | +1.4 (-1.7 to +5.0) |

The model's mistakes are 192 in 22 tasks; set B is 164 bugs in 24 tasks. In brackets: 95% intervals from resampling tasks.

## What it says

- **No benefit from seeing made-up bugs was detected,** on the model's mistakes or on new made-up bugs. The lean is the other way: on the
  model's mistakes at 20 inputs, checks written with bugs let through more in 10 tasks and fewer in 8.
- **A large benefit is unlikely in this setup.** The interval for the main result reaches down to 0.9 points in favour of seeing the bugs, and up to 8.6 points against.
- **It doesn't show that seeing bugs does harm.** At 5 inputs the interval excludes 0, but that is one of 24 comparisons, and not the one fixed in
  advance.
- **Single tasks weigh a lot.** In `stock_expiry`, the checks written with bugs let through 43 points more, mostly mistakes in how ties are ordered. Their
  author had written checks for ties, but the review struck them because they worked out the answer. The other author tested ties with small added
  cases, which are allowed. Without that task the main result is +1.5 (-1.7 to +5.0). On set B, `port_rules` pulls the other way: 34 points in favour of
  seeing the bugs. All this was looked up after the scores were seen.

## Also reported

| With minus without, 20 inputs | The model's mistakes on their own | Set B |
|---|---|---|
| Each grader on its own inputs, judged by its properties | 13.8% against 11.5%: +2.3 (-2.4 to +7.4) | 12.6% against 11.7%: +0.9 (-3.5 to +4.8) |
| Each grader's own inputs, judged by the right answer | 7.4% against 6.8%: +0.6 (-2.6 to +3.7) | 6.5% against 4.7%: +1.8 (-0.9 to +4.2) |
| For comparison: the first study's hardened grader | 16.9% | 15.2% |

- **Right solutions rejected:** none of 95 (48 kept aside, 47 from the model), by any new grader on any seed.
- **Properties struck in review** because they work out the answer: 25 of 805 written with bugs, 25 of 822 written without.
- **Rounds of feedback or rereading:** 28 with bugs, 27 without. 20 of the 24 authors with bugs needed only one round.
- **Inputs:** both kinds have 4.8 new ones among the first 20 on the shared inputs, and 4.6 on their own; the rest are changed copies. An own input is
  1,833 characters long on average with bugs, and 2,067 without.

## Did the review hide a benefit?

The review struck checks after the authors had their feedback, and nobody could repair the gaps. It struck equally many of each kind, but that needn't
cost both kinds the same. So the 25 graders it changed (13 with bugs, 12 without) were scored again as their authors left them. This was added
after the scores were seen, and written into the plan before it ran. `python -m convgate.before_review table` prints it.

| Mistakes that get through at 20 inputs | With bugs | Without | Difference in points |
|---|---|---|---|
| The model's mistakes on their own, before the review | 17.2% | 13.1% | +4.2 (-0.1 to +9.1) |
| The same, after it (the main result) | 18.2% | 14.8% | +3.4 (-0.9 to +8.6) |
| Set B, before the review | 14.2% | 13.6% | +0.6 (-3.7 to +4.5) |
| Set A, the bugs that half the authors saw, before the review | 12.9% | 11.0% | +1.9 (-1.3 to +5.4) |
| Set A, after the review | 13.6% | 11.2% | +2.4 (-0.8 to +6.1) |

- **The review doesn't explain the result at 20 inputs.** Before it, no benefit was detected either. At 200 inputs it did cost the graders written with bugs more:
  on the model's mistakes they went from 3.5% to 7.0%, the others from 3.1% to 5.0%.
- **Even on the bugs that half the authors had seen, no benefit was detected.** The authors without bugs caught about as many of those from the spec. That may be why the
  bugs added so little. (Here the properties run on the shared inputs, not on the ones their authors tuned them with.)

## Limits

- **"Hardening" here is mostly seeing the bugs.** Authors had to stop once set A was caught, and 20 of 24 were done after one round. So the
  test says little about long cycles of feedback.
- **The authors without bugs were asked to be careful.** Their brief told them to aim at ways to misread the spec, and to reread it line by line. Someone who
  writes checks in a hurry might gain more from a list of bugs.
- **One author per task and grader.** A difference of a few points could still be hidden.
- **One model wrote everything,** and the mistakes come from one older model, Haiku 4.5. The planner had seen the first study's scores.
- **Authors were kept apart by instruction, not by locks.** By their reports, none opened anything outside its folder.

## Changes along the way

- Eight reviewers judged the properties in place of one, as there were too many. Each read both graders of its three tasks without being told
  that there were two kinds.
- During the scoring, one author's own input generator crashed on 1 of its 40 seeds. The script now draws again after a crash. Nobody had looked at a
  score, no grader changed, and the main result doesn't use that generator.

## Checks

- The rates and differences at 5 and 20 inputs were worked out a second time by separate code and agree.
- All 1,538 tests pass.
- The scoring script gave the first study's places again for all 86 solutions of set B that the examples let through (10 seeds each).
- No rejection came from a time limit or a crash of the runner.
