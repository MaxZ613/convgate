# Newer models get it wrong less often, and usually by one mistake

*December 2026. A follow-up to "Do tests hardened on made-up bugs catch a model's real mistakes?" Claude, an AI model by Anthropic, wrote the tasks, tests, labels
and this text. A person set the question and made the main decisions.*

*Corrected on 29 December 2026: two answers we had counted as right are wrong, so many numbers changed a little. No conclusion changed.
[What we corrected](#what-we-corrected) has the details.*

## The question

In the first study, we asked an older model, Claude Haiku 4.5, to solve 24 small coding tasks, and checked how many of its wrong answers got past our automatic tests.
Almost none did. But its wrong answers had 3.4 mistakes each on average, and a test only has to notice one. When we repaired all but one of
them, a broken rule that was left got through our *hardened* tests, which are explained below, about one time in six.

So maybe our tests looked good because the model was making several mistakes at once. A newer model might make just one. Would the same tests then miss more of its wrong
answers?

## In short

We gave the same 24 tasks to two newer models, Claude Haiku 5.5 and Claude Sonnet 5, 10 times each, and changed nothing about the tests.

1. **The newer models' wrong answers usually hold one mistake.** The average is about 1.1, against about 3.5 for Haiku 4.5 on the same tasks. This is
   the solid part.
2. **More of their wrong answers got past our tests, but that evidence is fragile.** It was 17% and 14%, against 1% to 2% for Haiku 4.5. Two of the tasks carry most of the
   difference.
3. **The first is a likely reason for the second.** With one mistake, nothing else gives the answer away. In one task we can watch it happen. We can't show that it is the
   whole reason.

*What it means:* tests that catch an older model's wrong answers may not catch a newer one's. Check them again for each new model, and check them on
answers with a single mistake.

## What the hardened tests are

Whenever this post says that an answer got past "our tests", it means the *hardened* tests. Each task has its own, and they are the same ones as in the first study.

- **How they were made.** An AI author got the task's description and a set of deliberately wrong programs, and strengthened the tests until they caught
  nearly all of those. That is what "hardened" means.
- **What they do.** They run the program they are testing on three worked examples and then on 20 generated inputs.
- **How they judge.** For the generated inputs they don't know the right answer. They check that each result makes sense: a list is in order, say, or a total
  changes the right way when the input changes.
- **When an answer fails.** One bad result is enough. A wrong answer *passes*, or gets past the tests, if no result looks bad.

We use these because often nobody has a right answer to compare with. Tests that do know it catch more, as the first study showed.

## One mistake, not several

| | Haiku 4.5 | Haiku 5.5 | Sonnet 5 |
|---|---|---|---|
| Wrong answers, of 240 | 193 | 50 | 66 |
| Mistakes in them | 675 | 55 | 77 |

To compare fairly, we look only at tasks that both models of a pair got wrong at least once, and let each task count once.

<!-- CHART: grouped bar
title: Mistakes per wrong answer, on the same tasks
max: 4 | unit: mistakes
label,Haiku 4.5,newer model
Haiku 5.5 (14 tasks),3.49,1.06
Sonnet 5 (15 tasks),3.58,1.13
Caption: "The differences are -2.43 (95% interval -3.23 to -1.68) and -2.45 (-3.35 to -1.57)." -->

The newer model's number is lower in 13 of 14 tasks for Haiku 5.5 and in 14 of 15 for Sonnet 5. It isn't that their mistakes keep apart in some special way. They make far fewer of them, so two seldom
meet in the same answer.

A mistake only counted if repairing it made failures go away. Haiku 4.5's mistakes had been counted earlier, in the first study, so we checked that both rounds count the same way. We
slipped 37 of its answers in among the new ones and had them counted again. For 34 of the 37, the second count found exactly as many mistakes as the first, so the numbers can be compared.

## What gets past the tests

This table shows how many of each model's wrong answers pass the hardened tests, which run each answer on 20 generated inputs. Lower is better: a pass here means that a wrong answer
slipped through.

| | Haiku 4.5, same tasks | Newer model | Difference in points (95% interval) |
|---|---|---|---|
| Haiku 5.5 | 0.8% | 17.3% | +16.6 (1.6 to 35.1) |
| Sonnet 5 | 1.8% | 13.7% | +12.0 (1.5 to 26.0) |

By the rule we set beforehand, both differences count as detected. But look closer and they are shaky. Two tasks supply 73% to 80% of them. Without those two, the difference is about 4
points and could be chance. Another common test, chosen afterwards, gives p = 0.09 and 0.06, short of the usual 0.05.

It also doesn't mean that more bad code gets through overall. The newer models are wrong far less often. Of *all* their answers, 4.3% and 6.3% were wrong and still passed, against 0.9%
for Haiku 4.5, and with this few tasks that difference could be chance too.

## Watching it happen

One task works out pay for shifts. Its spec says that an employee's pay for a week is added up exactly and then rounded once, with an exact half cent rounded up. A tempting
shortcut is to round a little along the way. Then an exact half can land just below, and the pay is one cent short.

All 10 of Haiku 4.5's answers do this. So do all 9 of Sonnet 5's wrong ones.

| Who, and what else is wrong | Answers | Pass the hardened tests |
|---|---|---|
| Haiku 4.5, always with other mistakes | 10 | at most 2.5% of the time |
| Haiku 4.5, with the others repaired | 10 | always |
| Sonnet 5, with a second mistake | 1 | never |
| Sonnet 5, with only this one | 8 | always |

The mistake is the same. What changed is the company it keeps. One cent too little still looks like a sensible amount, so a test that doesn't know the right answer has nothing to object to.

It isn't always this neat. In the other tasks it also matters which mistake is left. Leaving out the two tasks that carry the result, the newer models' answers pass *less* often than
Haiku 4.5's repaired down to one mistake. So we see no sign that newer models' mistakes are sneakier one for one.

## A gap in our own tests

The other task that carries the result is about repeating room bookings. Two wrong answers from each newer model crash on a series that has no end date and repeats, for instance, only every 12 weeks. The spec allows that.
None of our 24,000 generated inputs contained one, so no test could catch it, however many inputs we ran. Six of Haiku 4.5's ten answers also let such a series run on without end, but each had other mistakes, and those got it caught. So the gap stayed hidden until a model made only this one.

One more wrong answer from each newer model nearly always gets past our tests in this task. We had counted both as right at first; see [What we corrected](#what-we-corrected).

## What this doesn't show

- **How big the effect is.** The ranges are wide, and there are only 14 and 15 tasks to compare. More tasks would help most.
- **How models do when they think first.** None of the three did here. With thinking on, Haiku 5.5 and Sonnet 5.5 got 1 of 180 answers wrong in our small pilots.
- **Anything about other companies' models,** or about tests that we didn't write.
- **That being newer or stronger is the cause.** The models differ in other ways too.
- **Two independent confirmations.** The two newer models share 10 tasks and are compared with the same older one.

Some details on trust:

- AI agents found and counted the mistakes, and no person checked these labels. They weren't told which model wrote what, but said that style let them guess which answers belonged together.
  Claude added the fifteen found in the correction, knowing which model wrote what.
- Only mistakes that show on the inputs we use to decide what is right are counted, for every model. The labellers saw a few others in the code.
- The rules for both comparisons were written down before we saw the results. The checks of how fragile they are, and the look at repaired answers, came afterwards.

## What we corrected

To decide which answers are right, we compare them with known right answers on inputs that the tests never see. For the room-booking task, those inputs had a gap. The task is to list the bookings in a
period, and a booking can be moved into it from a later date. In our inputs, that date was never more than about five days after the period. So a program that forgets bookings moved in from much later
looked right.

We added inputs with such moves and checked all answers to that task again. One answer from Haiku 5.5 and one from Sonnet 5 went from right to wrong. In four answers that were already wrong, we also found
five more mistakes.

Then we went through the rules of the other 23 tasks and found 19 more places, in 14 tasks, where our inputs could miss a plausible slip. Most were about rounding: ordinary computer arithmetic gets an exact
half slightly wrong. We added inputs for all of them and ran every answer to those tasks again. None of these three models' answers changed from right to wrong. Eight that were already wrong held one more mistake each: seven of Haiku
4.5's and one of Sonnet 5's. The first post's count of 665 for Haiku 4.5 is from before these corrections; it is now 675.

| | Before | After |
|---|---|---|
| Wrong answers, Haiku 5.5 and Sonnet 5 | 49 and 65 | 50 and 66 |
| Mistakes per wrong answer | 1.05 and 1.12 | 1.06 and 1.13 |
| Wrong answers that pass the hardened tests | 17.2% and 13.3% | 17.3% and 13.7% |

There may still be gaps that nobody has thought of.

## Earlier work

The idea that several bugs are easier to catch than one is old. Research on testing calls it the *coupling effect*: tests that catch simple faults will also catch most combinations of
them. [Offutt (1992)](https://doi.org/10.1145/125489.125473) found support for it in experiments. [Gopinath et al. (2017)](https://rahul.gopinath.org/publications/2017/03/13/icstw-the-theory/) worked on
the theory, including the cases where one fault hides another. Our result is the other side of it: tests that catch a combination may miss each fault alone.

One study seems to point the other way. [Stroebl et al.](https://arxiv.org/abs/2411.17501) found that when an answer passes a benchmark's standard tests, it is *more* likely to be wrong if it
comes from a weaker model. But that is another question. They ask how many of the passing answers are wrong, and weaker models simply give more wrong answers. We ask how many of the wrong answers pass. Both can be true.

We found no study that counts mistakes per wrong answer for older and newer models, or that links that number to what tests miss. It was a short search, and we read these papers only in part or as abstracts, so
one may exist.

Everything is public, with scripts that rebuild each number: [github.com/MaxZ613/convgate](https://github.com/MaxZ613/convgate). The two full reports are `docs/stronger-models.md` and `docs/mistakes-per-solution.md`.
