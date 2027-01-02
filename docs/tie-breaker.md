# When two AI answers disagree, can a third one settle it?

*2027-01-01. The questions, the procedure and the rule for "detected" were fixed in [tie-breaker-plan.md](tie-breaker-plan.md) before any third answer was looked at. A fresh AI
reviewer recomputed the main numbers with its own code and got the same. No new AI calls were made.*

## In short

[Comparing two answers](second-answer.md) says that something is wrong, not which one. So we asked a third time, and kept whichever answer the third agreed with.

1. **A third answer settles most disagreements, mostly the right way.** Of all disagreements between two different models, 55% ended with the right answer, 15% with a wrong one and 30% with none.
2. **It trades safety for answers.** Stopping at two different models keeps a wrong answer in 2.4% of draws, but keeps nothing in 37%. With a third answer that is 7.9% and 11%.
3. **Mixing models is at best a little better than asking one model three times:** 7.9% against 9.6% wrong answers kept. That is detected, but not once answers that fail the worked examples are left out, and three
   answers from Haiku 5.5, the better model, did about as well as the mix.
4. **Tests of the spec's rules settle it better than a third answer.** With our hardened tests as the judge, the right answer was kept in 90% of draws, against 81%.

*What it means:* if the rules can be written down as tests, let those decide. If not, a third answer is an easy second best, and where no two agree, a person has to look.

## What we compared

The saved answers to all 24 tasks, 10 each from Haiku 5.5 and Sonnet 5, on 20 inputs and 40 seeds. Two are compared. If they agree, the first is kept. If not, a third is asked for, and the one it agrees with is kept. If it agrees with neither,
nothing is kept. An answer that fails the worked examples agrees with nothing. Shares are averaged over every possible draw, then over tasks; ranges are 95% intervals from resampling tasks.

| Way | Right kept | Wrong kept | Nothing kept | Answers asked for |
|---|---|---|---|---|
| One answer alone | 75.8% (66.2% to 84.6%) | 13.1% (5.8% to 21.2%) | 11.0% | 1 |
| Two, one model | 66.7% (55.9% to 76.9%) | 6.7% (2.1% to 12.3%) | 26.6% | 2 |
| Two, different models | 60.5% (47.0% to 73.0%) | 2.4% (0.5% to 5.2%) | 37.1% | 2 |
| Up to three, one model | 79.2% (69.1% to 88.1%) | 9.6% (3.3% to 16.9%) | 11.2% | 2.27 |
| **Up to three, mixed** | 81.1% (70.1% to 90.3%) | 7.9% (2.7% to 14.0%) | 11.1% | 2.37 |
| Two different models, then the hardened tests | 89.5% (80.3% to 96.8%) | 4.5% (0.8% to 9.7%) | 6.0% | 2 |

**Main comparison, mixed minus one model:** wrong kept -1.7 points (-3.2 to -0.4), detected; right kept +1.9 (-0.8 to +4.5), not detected. Leaving out any one task, `shift_pay` included, doesn't change the first, and the sign flip agrees (p = 0.031).
Still, it is small, and the two differ in only 8 of the 24 tasks. The second would be detected without `irrigation_plan`. At 5, 50 and 200 inputs the picture is the same (wrong kept -0.8, -2.2 and -2.5).

**Against stopping at two different models,** the third answer brings 20.6 points more right answers (+14.6 to +26.6) and 5.5 points more wrong ones (+1.4 to +10.5). *(Not in the plan.)*

**Against one answer alone,** the mixed three keep fewer wrong answers (-5.2 points, -8.6 to -2.6) *and* more right ones (+5.2, +2.5 to +7.8). One answer alone must pass the worked examples too.

## When two different models disagree

This happened in 19 of the 24 tasks. Counting every disagreement once:

| Settled by | Right kept | Wrong kept | Nothing kept |
|---|---|---|---|
| A third answer | 55.4% (42.5% to 70.4%) | 14.7% (4.9% to 23.9%) | 29.8% (20.1% to 40.0%) |
| The tests | 78.3% (62.3% to 92.5%) | 5.6% (0.5% to 14.5%) | 16.1% (6.6% to 26.3%) |

The plan didn't say how to weight this. Counting every *task* once looks better, as then a task with few disagreements, which are easy to settle, counts as much as one with many. *The lower four rows were not in the plan.*

| The first two | Settled by | Tasks | Right kept | Wrong kept | Nothing kept |
|---|---|---|---|---|---|
| Any that differ | a third answer | 19 | 68.2% (56.3% to 79.3%) | 9.7% (3.5% to 16.6%) | 22.1% |
| | the tests | 19 | 83.5% (71.4% to 93.4%) | 3.5% (0.4% to 8.8%) | 13.0% |
| One of them right | a third answer | 19 | 74.2% | 7.8% | 18.1% |
| | the tests | 19 | 92.7% | 0 | 7.3% |
| Both wrong | a third answer | 10 | 0 | 26.5% | 73.5% |
| | the tests | 10 | 0 | 15.5% | 84.5% |

If both are wrong, nothing can lead to the right answer, and keeping nothing is the best outcome. The third answer gets there about three times in four.

**Where it goes wrong, it goes wrong badly.** In `irrigation_plan`, `shift_pay` and `uptime_report`, about 40% of mixed draws end in a wrong answer: one model keeps making the same mistake there, so its answers outvote the other's.
Three answers don't help against a mistake that one model nearly always makes.

## Is the mix worth it?

"One model" above is the average of two: three from Haiku 5.5 keep 82.8% right and 6.2% wrong, three from Sonnet 5 75.6% and 12.9%. The mix, at 81.1% and 7.9%, lies near the better one. Against Haiku 5.5 alone we can't tell a
difference (wrong kept +1.6 points, -5.4 to +8.3). *(Not in the plan.)* Nogueira et al. also found that no mix beat the best single model.

**Many disagreements are only an answer that fails the worked examples,** which anyone would notice and ask for again. Without such answers (23 tasks, not in the plan):

| Way | Right kept | Wrong kept | Nothing kept |
|---|---|---|---|
| Two, different models | 75.8% | 3.2% | 21.0% |
| Up to three, one model | 85.1% | 12.4% | 2.5% |
| Up to three, mixed | 87.2% | 10.0% | 2.8% |
| Two different models, then the tests | 91.9% | 3.9% | 4.2% |

The order stays the same, but mixed minus one model is no longer detected for wrong answers (-2.4 points, -6.1 to +0.4), and for right ones it is fragile (+2.1, +0.0 to +4.8; sign flip p = 0.13).

A weaker third model hardly helps: with Haiku 4.5 as the third, 63.8% right and 2.5% wrong are kept, close to stopping after two. Two answers from one model and the third from the other give the same as the mix (81.1% and 7.8%).

## The tests, and whether comparing is needed at all

Against the tests, a third answer keeps fewer right answers (-8.5 points, -14.6 to -3.3, detected). For the wrong ones we can't tell (+3.4, -1.0 to +8.7). That
rests on `room_bookings`, where the tests keep a wrong answer in 51% of draws and the third answer in 26%; without that task the tests would be better here too.

With such tests, one could also skip comparing and keep the first answer that passes them. *(Not in the plan.)*

| Way | Right kept | Wrong kept | Nothing kept | Answers asked for |
|---|---|---|---|---|
| Two different models, then the tests | 89.5% | 4.5% | 6.0% | 2 |
| The first of two models' answers that passes the tests | 90.4% | 6.4% | 3.3% | 1.19 |

Comparing first may save a few wrong answers (-1.9 points, -4.5 to just under 0), but that is fragile: the sign flip gives p = 0.11. So most of the gain comes from the tests. They aren't free: someone, here an AI, has to write and harden them
for each task.

## Limits

- **The same answers gave us the question,** so this is a follow-up and not an independent test. That mixed draws would keep fewer wrong answers was expected from the first report.
- 24 tasks, two models from one company, tasks picked because an older model gets some wrong, thinking off, and inputs from a generator that knows the spec's edges. In practice someone has to come up with the inputs.
- Draws from ten saved answers overlap a lot. The intervals treat the tasks as the unit, not the draws, and leave out the luck of which ten answers we got.
- Several questions were asked without a correction for that.
- More inputs help little: with 200 in place of 20, the mixed three keep 6.6% wrong ones, and 81.0% right ones.

## See the numbers

    python -m convgate.tie_breaker

It reads the saved runs, needs no Docker and takes about 10 seconds.
