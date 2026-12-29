# How often was our answer key wrong?

*2026-12-29. A short note. The questions were fixed in [answer-key-plan.md](answer-key-plan.md) before any answer was run on the new inputs. The plan said that fewer than 5 changed answers make a note, not a study.*

We call an answer right if it is right on 3,000 inputs per task. [truth-gaps.md](truth-gaps.md) lists 19 plausible slips in 14 tasks that those inputs would miss or nearly miss, found by reading the specs.
We added inputs for all 19 (2,590 in all) and ran every saved answer to those tasks on them.

## In short

1. **Almost nothing had slipped through.** Haiku 4.5, Haiku 5.5 and Sonnet 5 had 220 answers called right in the 14 tasks, and all 220 still are. So every wrong-answer count and passing rate stays as it was. We also
   ran Sonnet 4.6, which isn't in our main comparisons: one of its 57 changed. With it, that is 1 of 277 (0.4%; 95% interval 0% to 1.1%).
2. **The slips are real, though.** Models made 8 of the 19 (seven that give a wrong result, one about time or memory), but nearly always in answers that already failed for that or another reason.
3. **Eight answers that were already wrong hold one more mistake than we had counted.** That moves the [mistakes per wrong solution](mistakes-per-solution.md) a little and no conclusion.
4. **Comparing answers with each other had already found the one gap that mattered** for our three main models, `room_bookings`.

*What it means:* here, thousands of random inputs were a good enough answer key. The gaps were there, but answers that would have slipped through them were rare. That may not hold for other tasks or for better models, which make fewer
other mistakes that give a slip away.

## 1. Answers wrongly called right

| Model | Called right in the 14 tasks | Wrong on the new inputs |
|---|---|---|
| Haiku 4.5 | 16 | 0 |
| Haiku 5.5 | 108 | 0 |
| Sonnet 5 | 96 | 0 |
| Sonnet 4.6 (5 attempts per task) | 57 | 1 |

By task: 1 of 25 in `loan_schedule`; none in the other 13, which have 6 (`irrigation_plan`) to 26 (`cohort_retention`) answers called right.

The one is `loan_schedule` 01. It works out interest in floats, so an exact half cent can go the wrong way: 3 of 150 new inputs show it.

**`room_bookings` is apart,** as its gap was found by comparing answers: there, 2 answers changed on 2026-12-28. Over all 24 tasks and four models that makes 3 of 515 answers once called right. It is a lower
bound, as the 9 tasks without a listed gap were not run again.

## 2. Predicted slips that models really made

| Gap | Rated | Answers that make the slip |
|---|---|---|
| `shift_pay`, week on half a cent | medium | Haiku 4.5 10, Sonnet 5 9 |
| `grade_book`, exact half of a tenth | high | Haiku 4.5 9 |
| `survey_scale`, score on an exact half | medium | Haiku 4.5 9 (in 7 the inexact number also crashes the code) |
| `grade_book`, result exactly at a limit | high | Haiku 4.5 3 |
| `grade_book`, tie after a late deduction | medium | Haiku 4.5 3 |
| `uptime_report`, reports decades apart (time and memory) | medium | Haiku 4.5 1, Sonnet 5 1 |
| `rating_update`, first rating below 0 | medium | Haiku 4.5 1 |
| `loan_schedule`, half cent of interest | medium | Sonnet 4.6 1 |

That is 2 of the 5 gaps rated high and 6 of the 14 rated medium, so our rating didn't tell which slips come up. No answer that we could check made one of the other 11.

- Which labelled mistake is which predicted slip was sorted by hand (`SLIPS` in `convgate/gaps.py`).
- An answer counts if it fails the gap's inputs with only that mistake left, and passes them once it is repaired. For the Sonnet 4.6 answer we only read the code.
- Nine answers' slips could be shown only now: six in `grade_book`, two in `uptime_report`, one in `loan_schedule`. Labellers had seen several of them in the code, but no input proved them. All six in `grade_book` rest on
  one input of 450. The old inputs had caught the others, if rarely.
- **The new inputs showed no slip we hadn't predicted.** With all known mistakes repaired, all 200 labelled wrong answers pass every one of them. But there are others: two `invoice_run` answers sort tax classes wrongly, as the
  first study noted, and still no input shows it. One stretch: six `grade_book` answers use decimals of 28 digits,
  not floats, for the same slip.
- Sonnet 4.6's wrong answers were never labelled, so slips in those are not counted.

## 3. Would comparing answers have been a warning?

It would have pointed to the one task that mattered. [Comparing](second-answer.md) the answers of Haiku 4.5, Haiku 5.5 and Sonnet 5 on the graders' inputs showed answers called right that disagree only in `room_bookings`. That is
also the only task in which an answer of these three models has changed. Going through the specs took far more work and changed no other verdict of theirs.

The plan expected something else: that the comparison would have missed whatever changed here. The one changed answer is from Sonnet 4.6, which wasn't in the comparison, so we can't say. On the new inputs it does disagree
with the right answers, as each of these inputs has one right output. All of this rests on one gap found and one changed answer. It is an example, not a measurement.

## Limits

- **We found what somebody thought of.** An answer that passes the new inputs may still be wrong.
- Claude predicted the slips and wrote the inputs, and all answers are from Claude models.
- About half of the inputs of each rounding gap were picked so that a common float formula fails. Rarer formulas may still pass: in `invoice_run`, one float formula failed on at most 1 of 150 tries.
- For reports decades apart, a program with a single plain list for every minute would probably still fit into the memory.
- The interval treats tasks as the unit. With one changed answer it is rough.

## Where this departs from the plan

- The plan was about the three main models. Sonnet 4.6's answers were run too, and the only change is there, so we give both numbers.
- The plan wanted a slip shown by repairing that mistake alone. Most of these answers have several mistakes that fail the same inputs, so we repair all the others and look at what this one does.
- The plan took for granted that comparing had missed whatever changed; see section 3.

## See the numbers

    python -m convgate.gaps report
