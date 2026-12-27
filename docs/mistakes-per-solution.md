# How many mistakes are in a newer model's wrong solutions?

*2026-12-27. The question, the main result and the rule for "detected" were fixed in [count-plan.md](count-plan.md) before any solution was labelled. AI agents
found and repaired the mistakes. A fresh AI reviewer recomputed the main numbers with its own code and got the same.*

## In short

1. **When the newer models get a task wrong, it is usually by one mistake.** Haiku 5.5's wrong solutions hold 1.05 mistakes on average and Sonnet 5's 1.12, against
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
| Wrong solutions, mistakes in them | 49, 53 | 65, 74 |
| Mistakes per wrong solution | 1.05 | 1.12 |
| Haiku 4.5, same tasks | 3.46 | 3.51 |
| **Difference (main result)** | **-2.41 (-3.21 to -1.65)** | **-2.40 (-3.28 to -1.54)** |
| Tasks where it is lower | 13 of 14 | 14 of 15 |
| Without `shift_pay` and `room_bookings` | -2.27 (-3.17 to -1.44) | -2.25 (-3.25 to -1.31) |
| Wrong solutions with exactly one mistake | 91.8% (Haiku 4.5: 10.5%) | 86.2% (Haiku 4.5: 16.1%) |

Both count as detected, and leaving out any one task doesn't change that. The two models are not independent confirmations: they share 10 tasks and the same older model.

**Did we count the same way as in the first study?** 37 of Haiku 4.5's solutions were mixed in and counted again. 34 got the same number, and on average the
new count is 0.08 lower (-0.16 to 0.00). Against only those 37, counted in the same round by the same labellers, the differences are -2.16 and -2.12.

**Is it just that they make fewer mistakes?** Largely, yes. Over all attempts, right ones included, the newer models make 0.22 and 0.31 mistakes each and Haiku 4.5
makes 2.77. If every mistake came up independently at the rate we saw, a wrong solution would hold 1.06 and 1.10, against 3.41 and 3.49. That is close to what we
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
| The newer model, as written | 17.2% | 13.3% |

The last two rows look alike on average, but not task by task. Without `shift_pay` and `room_bookings` the newer models pass *less* often than the one-mistake copies: 4.8%
against 13.2%, and 5.8% against 16.8%. So which mistake is left matters too, and we see no sign that newer models' mistakes are harder to catch one for one.

| Share passing, by number of mistakes | 1 | 2 | 3 or more |
|---|---|---|---|
| Haiku 5.5 | 15.7% of 45 | 55.6% of 4 | none |
| Sonnet 5 | 24.8% of 56 | 3.6% of 9 | none |
| Haiku 4.5 | 6.6% of 27 | 0.9% of 43 | 0.0% of 123 |

These come from different tasks, so read them loosely. Three of Haiku 5.5's four solutions with two mistakes are in `room_bookings`, where our inputs miss a whole kind of booking.

## How it was counted

Five AI labellers got the 114 wrong solutions and the 37 of Haiku 4.5's under neutral numbers in a random order, one labeller per task, with the instructions of the first
study. Each mistake had to be proved by a repair that makes failures go away, and all 151 solutions come out right once repaired. Another agent
checked that mistakes were split and merged by one rule, and made one correction out of 241.

## Limits

- **Only mistakes our inputs can show are counted,** for every model. The labellers saw a few more in the code. The reviewer read 10 one-mistake solutions and found no second mistake.
- **Not perfectly blind.** Nobody was told which model wrote what, but all five labellers said that style let them guess which solutions belong together.
- **No person has checked these labels.** In the first study the user checked a sample.
- **Repeated attempts often share one mistake,** so the evidence is the 14 and 15 tasks, not the 114 solutions.
- **The comparisons with repaired copies, and the calculation with independent mistakes, were thought of after the counts were known.** The copies hold convention mistakes only.
- Thinking was off, all models are from one family, and the tasks and tests are ours.

## See the numbers

    python -m convgate.counting

The labels are in `counting/labels/` by neutral number, and `counting/key.json` says which solution each number is.
