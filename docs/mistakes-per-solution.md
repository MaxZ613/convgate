# How many mistakes are in a newer model's wrong solutions?

*2026-12-27. The question, the main result and the rule for "detected" were fixed in [count-plan.md](count-plan.md) before any solution was labelled. AI agents
found and repaired the mistakes. A fresh AI reviewer recomputed the main numbers with its own code and got the same.*

*Corrected 2026-12-28: two more solutions count as wrong, and five hidden mistakes in four others were found. The numbers below are the corrected ones; no conclusion
changed. Updated again on 2026-12-29, when eight answers turned out to hold one more mistake each. See [before and after](#before-and-after-the-correction).*

## In short

1. **When the newer models get a task wrong, it is usually by one mistake.** Haiku 5.5's wrong solutions hold 1.06 mistakes on average and Sonnet 5's 1.13, against
   about 3.5 for Haiku 4.5 on the same tasks. Unlike the [earlier result](stronger-models.md), this one is not fragile.
2. **That is about what to expect from a model that makes fewer mistakes.** If each mistake is rare, two seldom meet in one solution.
3. **It is a likely reason why more of their wrong solutions get past the tests:** nothing else gives the mistake away. In `shift_pay` we can see it
   happen. Elsewhere it also depends on which mistake is left, so this is not shown to be the whole reason.

*What it means:* a test suite that catches an older model's wrong answers may owe that to the answers having several things wrong. To see what a suite
can really catch, check it against solutions with a single mistake.

## The numbers

Mistakes per wrong solution, averaged over a task's solutions and then over the tasks that both models of a pair got wrong at least once.

| | Haiku 5.5 | Sonnet 5 |
|---|---|---|
| Wrong solutions, mistakes in them | 50, 55 | 66, 77 |
| Mistakes per wrong solution | 1.06 | 1.13 |
| Haiku 4.5, same tasks | 3.49 | 3.58 |
| **Difference (main result)** | **-2.43 (-3.23 to -1.68)** | **-2.45 (-3.35 to -1.57)** |
| Tasks where it is lower | 13 of 14 | 14 of 15 |
| Without `shift_pay` and `room_bookings` | -2.28 (-3.17 to -1.46) | -2.30 (-3.31 to -1.33) |
| Wrong solutions with exactly one mistake | 92.0% (Haiku 4.5: 10.5%) | 83.3% (Haiku 4.5: 16.1%) |

Both count as detected, and leaving out any one task doesn't change that. The two models are not independent confirmations: they share 10 tasks and the same older model.

**Did we count the same way as in the first study?** 37 of Haiku 4.5's solutions were mixed in and counted again. 34 got the same number, and on average the
new count is 0.08 lower (-0.16 to 0.00). Against only those 37, counted in the same round by the same labellers, the differences are -2.15 and -2.17.

**Is it just that they make fewer mistakes?** Largely, yes. Over all attempts, right ones included, the newer models make 0.23 and 0.32 mistakes each and Haiku 4.5
makes 2.81. If every mistake came up independently at the rate we saw, a wrong solution would hold 1.07 and 1.12, against 3.43 and 3.56. That is close to what we
counted. (In a task with only one kind of mistake the match is automatic.) So the newer models' mistakes aren't of a specially lonely kind. There are just fewer.

## Does it explain why more of them pass?

**`shift_pay` shows it directly.** All 9 of Sonnet 5's wrong solutions round pay along the way instead of adding it up exactly. The 8 with only that mistake always pass the hardened
grader at 20 inputs. The one with a second mistake never does. All 10 of Haiku 4.5's solutions have the same mistake, always with others, and pass at most 2.5% of the time. Repaired down to that
one mistake, all 10 always pass.

**In general it is big enough, but not proven.** Copies of Haiku 4.5's solutions with one convention mistake left pass far more often than the whole solutions:

| Share passing hardened, 20 inputs | Haiku 5.5's tasks | Sonnet 5's tasks |
|---|---|---|
| Haiku 4.5, as written | 0.8% | 1.8% |
| Haiku 4.5, repaired down to one mistake | 16.5% | 19.4% |
| The newer model, as written | 17.3% | 13.7% |

The last two rows look alike on average, but not task by task. Without `shift_pay` and `room_bookings` the newer models pass *less* often than the one-mistake copies: 4.8%
against 13.2%, and 5.8% against 16.8%. So which mistake is left matters too, and we see no sign that newer models' mistakes are harder to catch one for one.

| Share passing, by number of mistakes | 1 | 2 | 3 or more |
|---|---|---|---|
| Haiku 5.5 | 17.4% of 46 | 44.2% of 3 | 90.0% of 1 |
| Sonnet 5 | 27.0% of 55 | 3.0% of 11 | none |
| Haiku 4.5 | 6.6% of 27 | 1.0% of 40 | 0.0% of 126 |

These come from different tasks, so read them loosely. Three of Haiku 5.5's four solutions with two or more mistakes are in `room_bookings`, where our inputs miss a whole kind of booking.

## How it was counted

Five AI labellers got the 114 solutions then known to be wrong and the 37 of Haiku 4.5's under neutral numbers in a random order, one labeller per task, with the instructions of the first
study. Each mistake had to be proved by a repair that makes failures go away, and all 151 solutions came out right once repaired, on the inputs of that time. Another agent
checked that mistakes were split and merged by one rule, and made one correction out of 241.

## Limits

- **Only mistakes our inputs can show are counted,** for every model. The labellers saw a few more in the code. The reviewer read 10 one-mistake solutions and found no second mistake.
- **Not perfectly blind.** Nobody was told which model wrote what, but all five labellers said that style let them guess which solutions belong together.
- **Seventeen labels were added later,** by Claude, who knew which model wrote what; see below.
- **No person has checked these labels.** In the first study the user checked a sample.
- **Repeated attempts often share one mistake,** so the evidence is the 14 and 15 tasks, not the 116 solutions.
- **The comparisons with repaired copies, and the calculation with independent mistakes, were thought of after the counts were known.** The copies hold convention mistakes only.
- Thinking was off, all models are from one family, and the tasks and tests are ours.

## Before and after the correction

The truth inputs for `room_bookings` missed a kind of mistake: a solution that works out a series' dates only up to some time after the period loses bookings moved in from later. The inputs were
[extended](stronger-models.md#before-and-after-the-correction), and every labelled solution of the task, repaired, ran on the new ones. That showed:

- Haiku 5.5: one more wrong solution (09) with one mistake, and a third mistake in 03.
- Sonnet 5: one more wrong solution (09) with one mistake, and a second mistake in 03.
- Haiku 4.5: one more mistake in 07, and two more in 08. One of these, counting every year as 52 weeks, the first labeller had seen but couldn't prove.

| Mistakes per wrong solution, minus Haiku 4.5 | Haiku 5.5 | Sonnet 5 |
|---|---|---|
| Before | -2.41 (-3.21 to -1.65) | -2.40 (-3.28 to -1.54) |
| After | -2.43 (-3.22 to -1.66) | -2.41 (-3.30 to -1.54) |
| After the other tasks, 2026-12-29 | -2.43 (-3.23 to -1.68) | -2.45 (-3.35 to -1.57) |

**2026-12-29: the other tasks.** Inputs for 19 more gaps in 14 tasks changed no verdict of these three models ([answer-key.md](answer-key.md)). All labelled wrong solutions of those tasks, repaired, ran on
them, and eight still failed: six of Haiku 4.5's in `grade_book` (decimals of 28 digits aren't exact), one of its in `uptime_report` and one of Sonnet 5's there (they go through every minute between reports
decades apart). Haiku 4.5's total went from 668 to 675 and Sonnet 5's from 76 to 77. Two of the six were also among the 37 counted twice, and got the mistake in both counts. Twenty more of the copies
"repaired down to one mistake" hold one of these too.

The first three finds in Haiku 4.5's solutions are in `counting/found_later/`. The first study's own labels and tables stay as the user checked them. Four of the copies "repaired down to
one mistake" above were made from 07 and 08 and hold a hidden mistake too.

## See the numbers

    python -m convgate.counting

The labels are in `counting/labels/` by neutral number, and `counting/key.json` says which solution each number is.
