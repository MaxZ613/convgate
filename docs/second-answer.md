# Can a second AI answer check the first?

*2026-12-28. The question, the main result and the rule for "detected" were fixed in [second-answer-plan.md](second-answer-plan.md) before any two answers
were compared. A fresh AI reviewer recomputed the main numbers with its own code and got the same. No new AI calls were made.*

## In short

When nobody has the right answer, you can ask an AI again and compare the two answers. If they differ on some input, the first one is flagged.

1. **A different model is a better checker than the same model asked again.** It missed 6.7% of the wrong answers; the same model missed 17.2%. The
   difference holds up in every check we planned, but three of the 19 tasks supply most of it.
2. **It costs more false alarms.** With a different model, 28% of the right answers were flagged too, because the *second* answer was wrong. With the same model it was 16%.
3. **Tests that check the rules of the spec did about as well as asking the same model again, without a single false alarm.** These are our hardened tests, which don't know the
   right answers either. They missed 13.1%. A different model missed fewer than they did.
4. **When the same model gets it wrong twice, the two wrong answers often agree:** 59% of the time on 20 inputs. Two wrong answers from different models agreed 3% of the time.

*What it means:* two answers from the same model that agree are weaker evidence than they look. If you check by asking again, ask a different model, and expect
to look at a good many right answers that were flagged.

## What we compared

We used the saved answers to our 24 programming tasks: 10 per task from Haiku 5.5 and 10 from Sonnet 5. Of these 480, 116 are wrong, in 19 tasks. Each answer was
checked by every other answer to its task. An answer passes if it gets the three worked examples right and then gives the same output as the checker on 20 inputs, repeated for
40 random draws of inputs.

- A **miss** is a wrong answer that passes. A **false alarm** is a right answer that is flagged.
- Rates are averaged over a task's answers, then over tasks. Ranges in brackets are 95% intervals from resampling tasks.

| Check | Misses | False alarms |
|---|---|---|
| Same model again | 17.2% (6.5% to 29.1%) | 15.6% (10.2% to 22.0%) |
| A different model | 6.7% (1.9% to 13.1%) | 27.5% (16.9% to 39.7%) |
| Hardened tests | 13.1% (4.0% to 25.0%) | 0 (at most 12% of tasks) |
| Same model and hardened tests | 7.8% (2.1% to 16.0%) | 15.6% (10.2% to 22.0%) |
| A different model and hardened tests | 6.5% (1.8% to 12.8%) | 27.5% (16.9% to 39.7%) |

**Main result: a different model minus the same one: -10.5 points of misses (-20.4 to -2.3), detected.** The false alarms go the other way: +11.9 points (+3.7 to +22.4).

- Against the hardened tests, a different model misses 6.4 points less (-13.2 to -1.2). For the same model we can't tell: +4.1 points (-6.5 to +15.8), so a real difference
  of up to about 16 points could have gone unseen.
- With the hardened tests added, the choice of model matters little for misses: 7.8% against 6.5%.
- The worked examples alone already stop 53 of the 116 wrong answers. Among the other 63, misses are 33.7% with the same model, 12.8% with a different one and 25.6% with
  the hardened tests. *(Not in the plan.)*

## Why a different model does better

Two things work together, and we can't say which matters more:

- **It is less often wrong on the same task.** When an answer is wrong, 39% of the same model's other answers are wrong too, but only 16% of the other model's. *(Not in the plan.)*
- **When it is wrong, it is rarely wrong in the same way:** 3.3% of wrong pairs from different models agree, against 58.7% from the same model.

Most misses with the same model (14.5 of the 17.2 points) come from a second answer that is wrong as well. With a different model most (5.8 of 6.7) come from a right one: the 20 inputs
just didn't show the mistake. So more inputs help the different model and barely the same one. At 200 inputs they miss 0.9% and 14.4%.

**The false alarms have the same source.** Right answers come mostly from the model that is good at a task, and then the other model is the weaker one. Taking the models one at a time, the
difference in false alarms isn't detected: +4.1 points for Haiku 5.5 (-10.8 to +18.8) and -1.7 for Sonnet 5 (-14.9 to +12.7). The difference in misses stays: -7.3 (-19.0 to -0.2) and -9.6
(-22.5 to -0.4), both only just.

**A weak checker raises alarms about everything.** With the older Haiku 4.5 as checker, only about 1% of the newer models' wrong answers got through, but about 80% of their right ones were flagged.

## How solid is it?

- By the plan's rules it is not fragile: both statistical tests find it (sign flip p = 0.015), also without `shift_pay` and `room_bookings`, and leaving out any one task doesn't change that.
- **It does rest on few tasks.** The two checks differ in only 8 of 19 tasks. Without the three with the largest gaps (`uptime_report`, `irrigation_plan`, `version_pick`),
  picked after seeing the results, 2.2 points are left (-5.0 to 0.0).
- Both are Claude models. Another company's model might share fewer mistakes, or not.
- The tasks were picked because Haiku 4.5 gets some of them wrong, thinking was off, and the inputs come from a generator that knows the spec's edge cases.
- In [earlier work](second-answer-plan.md#earlier-work-searched-2026-12-27) we found nobody who compared the two kinds of checker on single answers, false alarms included. It was a short search.

## Two answers we had marked right were wrong

The comparison showed a gap in our truth check. Two `room_bookings` answers, one from each model (number 09 of both), stop working out a series' dates too soon after the period. They lose bookings that were
moved back into it from a later date. The spec is clear that these count, and all four of our correct solutions keep them. The truth inputs never moved a date from that far away.

The truth check has since been [extended](rules.md) and run again on every answer to that task, and these two now count as wrong, here and in [stronger-models.md](stronger-models.md) and
[mistakes-per-solution.md](mistakes-per-solution.md).

- **It changes nothing that matters.** With the first labels (114 wrong, 366 right) the main result was the same to the decimal: -10.5 points (-20.4 to -2.3). The false alarms were 16.0% and 28.0%, and the
  hardened tests missed 12.8% and had under 0.1% of false alarms. Those false alarms were the two answers: the tests had been right to reject them.
- No other task has two answers marked right that disagree, but a mistake that all of them share wouldn't show. *Added 2026-12-29:* we have since looked for such gaps in the specs and closed 19 in 14 tasks. No
  verdict of these models changed, so the numbers here stay ([answer-key.md](answer-key.md)).

## See the numbers

    .venv/Scripts/python.exe -m convgate.second_answer table

It reads the saved runs in `results/second_answer/` and needs no Docker. `room_bookings` Sonnet 5 04 often runs out of time, so its exact numbers depend on how busy the PC is.
