# Plan: do the same tests miss more of a stronger model's wrong answers?

Status: step 1 done on 2026-12-26: Haiku 5.5 and Sonnet 5 go on, Sonnet 4.6 doesn't. Step 2's 240 calls and main result done on 2026-12-27, see [stronger-models.md](stronger-models.md). Its second result, the mistakes per wrong solution, is in [mistakes-per-solution.md](mistakes-per-solution.md).

## The question

[gauge.md](gauge.md) shows that a solution with one mistake gets past the hardened grader far more often than one with three (19.0% against 0.5%). If stronger
models leave fewer mistakes in each wrong solution, the same tests miss more of their wrong solutions. Do they?

| If yes | If no |
|---|---|
| A test checked on an older model's failures must be checked again for newer ones, and strong models' scores are the most inflated | One check lasts, and the count of mistakes matters less in practice |

## The main risk, and how step 1 deals with it

Haiku 5.5 and Sonnet 5.5, both thinking, got 1 of 120 wrong on six of our tasks. Without wrong solutions there is nothing to measure. So step 1 asks
newer models **without thinking**, on all 24 tasks. That may bring mistakes back, and it is fairer: Haiku 4.5 didn't think either, so age and
thinking are no longer mixed up.

## Step 1: a cheap screening

| Model, thinking off | Calls | Expected cost |
|---|---|---|
| Haiku 5.5 | 120 | about $0.20 |
| Sonnet 4.6 | 120 | about $4 |
| Sonnet 5 | 120 | about $3.50 |

- 24 tasks, 5 attempts each, the same prompt and reply limit as for set C. Haiku 4.5's 240 solutions are already there.
- **About $8 in all, and the script stops at $15.** The estimate takes 1,250 to 1,700 tokens in and 1,700 to 2,500 out per call, near what earlier calls used.
- Each solution then goes through the truth check in Docker. No grader is run yet.

**Go on** with a model that has at least 20 wrong solutions in at least 6 tasks. **If no model has,** stop and report that. Harder tasks would then be the only way, and
building them is a separate decision.

## Step 1's result (2026-12-26)

All 360 replies were complete and usable; they cost $9.08. `python -m convgate.stronger check` gives:

| Model, thinking off | Wrong solutions | In how many of 24 tasks | Rule |
|---|---|---|---|
| Haiku 5.5 | 29 of 120 | 12 | go on |
| Sonnet 4.6 | 18 of 120 | 8 | too few |
| Sonnet 5 | 35 of 120 | 13 | go on |

No grader has been run on them, so nothing here answers the question yet. In a few tasks a model got all 5 wrong; those were read against
the spec before any grader was run (Haiku 5.5's and Sonnet 5's only). In all four tasks the spec states the rule that was broken:

- `shift_pay`, Sonnet 5: pay is added up in rounded decimals, where the spec wants an exact sum, so exact half cents go wrong. One solution also orders its list wrongly.
- `uptime_report`, Sonnet 5: counts reports instead of different probes. All 5 solutions fail on the same inputs.
- `irrigation_plan`, Haiku 5.5: ignores heavy rain that falls on an off day. All 5 solutions fail on the same inputs.
- `room_bookings`, both: several solutions list the dates of a series without an end until the calendar runs out, and crash or time out. The others give
  wrong entries; what is wrong in those was not worked out one by one.

## Step 2: only if step 1 finds enough

1. **More attempts,** up to 10 per task, for the models that qualified: 240 calls (Haiku 5.5 and Sonnet 5, attempts 6 to 10), about $3, and the script stops at $5.
2. **Main result:** the share of a model's wrong solutions that pass the frozen hardened grader at 20 inputs, minus Haiku 4.5's share on the same tasks. No labels needed.
3. **Second result:** mistakes per wrong solution, minus Haiku 4.5's on the same tasks. AI labellers find and repair the mistakes as before, without being told the
   model, with some of Haiku 4.5's solutions mixed in to see that they count the same way. This is the heavy part, on the user's plan.
4. A difference counts as detected only if its 95% interval, resampling tasks, excludes 0. We publish whichever way it comes out.

## Limits known in advance

- With 20 to 60 wrong solutions per model, only a large difference will show.
- Results hold for models with thinking off, which is not how strong models are mostly used.
- "On the same tasks" favours the tasks that stronger models still fail. These may be the tasks with the subtlest rules, whatever the number of mistakes.
- Three models of one family. It can't show a general law.

## Changes

- 2026-12-26, before any call: effort is set to `high` for all three models, because Haiku 5.5 would otherwise run at `medium`. The script counts the longest
  possible reply of every running call against the $15, so it can't go over. The likely cost is nearer $7.
- 2026-12-26, after step 1 and before any grader was run: the user approved the 240 calls above. `check` still applies the rule for going on to
  attempts 1 to 5 only.
- 2026-12-27, after the main result was known: added checks of how fragile it is (`stronger_score doubts`). They don't change the rule for "detected".
