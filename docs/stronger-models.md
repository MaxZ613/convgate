# Do the same tests miss more of a newer model's wrong answers?

*2026-12-27. The question, the main result and the rule for "detected" were fixed in [stronger-models-plan.md](stronger-models-plan.md) before any
grader was run. The checks under "How fragile it is" were thought of afterwards. 600 new calls to three models, $12.08. A fresh AI reviewer
recomputed the main numbers with its own code and got the same.*

*Corrected 2026-12-28: one `room_bookings` solution of each newer model had counted as right and is wrong. The numbers below are the corrected ones; no conclusion changed. See
[before and after](#before-and-after-the-correction).*

## In short

1. **On our tasks, yes, but the evidence is fragile.** Our hardened grader (20 inputs) passes 17.3% of Haiku 5.5's wrong solutions, against 0.8% of
   Haiku 4.5's on the same tasks: +16.6 points (1.6 to 35.1). For Sonnet 5 it is 13.7% against 1.8%: +12.0 points (1.5 to 26.0). By the
   rule fixed beforehand both count as detected.
2. **Two of the tasks supply 73 to 80% of it.** Without them the difference is about 4 points and no longer detected. A stricter test over tasks
   gives p = 0.09 and 0.06.
3. **It doesn't mean more wrong code gets through.** The newer models are wrong less often. The share of *all* their attempts that is wrong and still passes is higher (4.3% and
   6.3%, against 0.9%), but that difference is not detected.
4. **A hint at why:** in `shift_pay`, Sonnet 5's mistake that slips through is in all 10 of Haiku 4.5's wrong solutions too. There,
   other mistakes give it away. Counted since: the newer models' wrong solutions hold 1.1 mistakes, Haiku 4.5's about 3.5, see [mistakes-per-solution.md](mistakes-per-solution.md).

*What it means:* don't assume that tests which caught an older model's failures will catch a newer one's. Check them again.

## The numbers

Haiku 5.5 and Sonnet 5 wrote 10 solutions for each of the 24 tasks, with thinking off. Sonnet 4.6 wrote 5, had too few wrong ones (18) and was left out, as planned.

| | Haiku 5.5 | Sonnet 5 | Haiku 4.5 (first study) |
|---|---|---|---|
| Wrong solutions | 50 of 240 | 66 of 240 | 193 of 240 |
| Tasks with a wrong solution | 14 | 15 | 22 |

Share of wrong solutions that pass, on the tasks that both models of a pair got wrong at least once. Each task counts once.

| Hardened grader | Haiku 5.5 | Haiku 4.5, same 14 tasks | Sonnet 5 | Haiku 4.5, same 15 tasks |
|---|---|---|---|---|
| 5 inputs | 26.1% | 1.9% | 27.8% | 4.0% |
| **20 inputs (main result)** | **17.3%** | **0.8%** | **13.7%** | **1.8%** |
| 50 inputs | 13.2% | 0.3% | 8.5% | 1.3% |
| 200 inputs | 12.0% | under 0.1% | 7.2% | 1.0% |

At 50 and 200 inputs the interval of the difference includes 0 for both models. The other graders point the same way; `table` prints them all.

## How fragile it is

| Hardened, 20 inputs, minus Haiku 4.5 | Haiku 5.5 | Sonnet 5 |
|---|---|---|
| All shared tasks | +16.6 (1.6 to 35.1) | +12.0 (1.5 to 26.0) |
| Tasks where it is higher, lower, equal | 5, 2, 7 | 6, 2, 7 |
| Without `shift_pay` | +10.2 (0.0 to 24.7) | +6.5 (-0.1 to 14.3) |
| Without `room_bookings` | +11.3 (0.0 to 28.0) | +9.8 (-0.1 to 23.9) |
| Without both | +3.9 (-1.0 to 10.6) | +3.7 (-1.4 to 9.2) |
| Sign flip over tasks, two-sided p | 0.09 | 0.06 |

An end shown as 0.0 is just below 0. For Haiku 5.5, leaving out `port_rules` also undoes it.
Haiku 5.5's `shift_pay` rests on a single wrong solution. The two models are not two independent confirmations: they share 10 tasks
and the same older model to compare with.

## What slips through in the two tasks

- **`shift_pay`: a known gap in the grader.** Before the first study, a blind review struck the hardened grader's exact checks of pay. So it misses pay that is a cent
  off because decimals were rounded along the way (8 of Sonnet 5's 9 wrong solutions), and a wrong choice between night and holiday pay (Haiku 5.5's only one).
- **`room_bookings`: a gap in all our inputs.** Two wrong solutions of each model are never caught by any grader, even with 200 inputs. They crash on a booking
  series without an end that repeats, for instance, every 12 weeks. The spec allows steps of up to 12. In the graders' 24,000 inputs the
  longest step of such a series is 4. One more solution of each model, found later, passes the hardened grader nearly always (39 of 40 seeds at 20 inputs): it loses bookings that are moved into the period from
  a date well after it.

Both are real breaches of rules the spec states. The reviewer rebuilt both `shift_pay` mistakes from the spec and found them at fault on the recorded inputs.

Of the wrong solutions that get past the three examples, 16 of 27 (Haiku 5.5) and 17 of 36 (Sonnet 5) are rejected at exactly the same places as a copy of
a Haiku 4.5 solution with one single mistake left in. That suggests old mistakes on their own, not new kinds. Equal places don't prove an equal mistake.

## Tasks a model failed nearly every time

These were read against the spec before scoring, in case the spec was to blame. It wasn't. Four are in the [plan](stronger-models-plan.md). Two came up in the second round:

- `survey_scale`, Haiku 5.5, 9 of 10 wrong: lists people by the place of their first sheet, where the spec says the sheet that is used.
- `version_pick`, Sonnet 5, 6 of 10 wrong: for `below`, accepts an unfinished version of the same number, which the spec rules out.

In both, all of these solutions fail on the same inputs. Repeated attempts often share one mistake, so 50 and 66 wrong solutions carry less evidence than they seem to.

## What it doesn't show

- **Why.** Fewer mistakes per wrong solution are a likely reason, not a proven one: [mistakes-per-solution.md](mistakes-per-solution.md).
- **That "stronger" is the cause.** The models also differ in age and training, and only tasks a newer model still fails are compared.
- **Anything about models that think,** other families of models, or tests written by others.
- **How large the effect is.** The intervals are wide, and Haiku 4.5's share is so near 0 that a ratio would mean little.

Small differences in the calls: the newer models ran at effort `high` with thinking switched off explicitly; Haiku 4.5 had neither setting and didn't think.

One solution (`room_bookings`, `claude-sonnet-5/04`) is so slow that its 40 seeds were scored in 24 parallel parts, with the same functions, and
joined. Many of its rejections are for exceeding the 5 seconds the spec allows, so their exact place depends on the PC. Left out, or counted as always or never passing, it
moves Sonnet 5's result by less than 1 point, and the interval still excludes 0 (the reviewer's calculation).

## Before and after the correction

The truth check decides which solutions are wrong. Its inputs for `room_bookings` never moved a booking into the period from a date more than about 5 days later, and only 300 of its inputs were used
for this slow task. We found out when we [compared answers with each other](second-answer.md). It now has 300 more inputs with moves from up to 450 days away, and a solution must pass all 3,300 to
count as right. All 25 solutions of the newer models, Haiku 4.5's 10 and our 18 hand-written ones ran again. Exactly two verdicts changed: number 09 of Haiku 5.5 and of Sonnet 5.

| | Haiku 5.5, before | after | Sonnet 5, before | after |
|---|---|---|---|---|
| Wrong solutions | 49 | 50 | 65 | 66 |
| Passing hardened, 20 inputs | 17.2% | 17.3% | 13.3% | 13.7% |
| Minus Haiku 4.5 | +16.5 (1.6 to 34.9) | +16.6 (1.6 to 35.1) | +11.5 (1.5 to 25.3) | +12.0 (1.5 to 26.0) |
| Without the two largest tasks | +3.9 (-1.0 to 10.6) | the same | +3.7 (-1.4 to 9.2) | the same |
| Wrong and passing, of all attempts | 3.9% | 4.3% | 5.9% | 6.3% |

One detail did change: leaving out `cohort_retention` no longer undoes Sonnet 5's result. Since 2026-12-29 the truth inputs of 14 other tasks
have been extended too, for 19 gaps. No verdict of these three models changed, so all numbers here stay; one of Sonnet 4.6's did (19 wrong, still too few). See [answer-key.md](answer-key.md).

## See the numbers

    python -m convgate.stronger check           # which solutions are wrong (needs Docker)
    python -m convgate.stronger_score table     # the comparison, all graders
    python -m convgate.stronger_score doubts    # how fragile it is
