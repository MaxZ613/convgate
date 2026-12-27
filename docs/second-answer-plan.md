# Plan: can a second AI answer check the first?

*2026-12-27. Draft, not approved. Nothing has been run. To be fixed before any two answers are compared.*

When nobody has the right answer, a common check is to ask an AI again and compare the two answers. If they differ, at least one is wrong. If both hold
the same mistake, the check says nothing. We ask:

1. **Is a different model a better checker than the same model asked again?**
2. **Does comparing two answers miss fewer wrong ones than our hardened tests,** which don't know the right answer either?
3. **What does it cost in false alarms?** A right answer also gets flagged when the *second* one is wrong.

## What we use

- The saved answers to our 24 tasks: 10 per task from each of Haiku 5.5, Sonnet 5 and Haiku 4.5. The first two gave 114 wrong answers, in 19 tasks.
  The truth check has already said which are right.
- No new tasks and no paid calls. The answers run in Docker as before, on inputs the hardened grader already uses. No grader changes.

## The check

An answer is the *candidate*, another one the *checker*. As with the hardened grader, the candidate must first get the three worked examples right. Then both run on the same 20 inputs, and
the candidate is **flagged** if the two ever differ, or if it crashes or runs out of time. This is repeated for the grader's 40 seeds. An answer never checks itself.

Two specs allow more than one right output: `daily_z` (a tolerance) and `window_top` (ties). There, outputs count as the same if the spec lets them both stand for one right answer; the rule is
written and tested on our hand-written correct solutions first.

- **Miss rate:** the share of checks that a wrong candidate passes.
- **False alarm rate:** the share of checks in which a right candidate is flagged.

Both are averaged over checkers, then a task's candidates, then tasks. Intervals come from resampling tasks.

**The two are always shown together.** A checker that is always wrong in its own way flags everything, and would look perfect on misses alone.

## What is reported

1. **Main result:** for the wrong answers of Haiku 5.5 and Sonnet 5, the miss rate when the *other* of the two checks, minus the miss rate when the *same* model
   does. "Detected" if the 95% interval excludes 0. These two are right about equally often (80% and 73%), which makes the comparison fairer than with Haiku 4.5.
   The false alarm rates get the same comparison beside it.
2. **Against the hardened tests:** miss and false alarm rates of both kinds of checker and of the hardened grader, on the same candidates and inputs, and of the two methods used together.
3. **Why misses happen:** whether the checker was right (the 20 inputs didn't show the mistake) or wrong in the same way. If both are wrong: how often they agree.
4. **Descriptive:** the same with Haiku 4.5 as candidate and as checker; 5, 50 and 200 inputs; each model by itself.
5. **How fragile it is:** the main result without `shift_pay`, without `room_bookings`, without both, leaving out each task in turn, and a sign flip over tasks. If it holds by only one of the
   two tests, or only with those two tasks, it is called fragile in the first sentence.

## What each result would mean

| Result | Meaning |
|---|---|
| The other model misses clearly less | Ask a different model, not the same one twice |
| No detectable difference | A second model may bring little; we say how big a difference we could have missed |
| Both miss a lot | Two AI answers that agree are weak evidence, whoever wrote them |
| Few misses, many false alarms | It works as an alarm, but someone has to look at each one |

We publish whichever way it comes out.

## Limits known in advance

- **We have already seen part of it.** In `shift_pay`, all of Haiku 4.5's answers and all of Sonnet 5's wrong ones share one mistake. That gave us the idea, so results without that task are shown too.
- Only 19 tasks have a wrong answer to check, so only a large difference will show; earlier comparisons here had intervals about 25 to 35 points wide.
- Both models are Claude models. Another company's model may share fewer mistakes, or not; this can't tell.
- The tasks were chosen because Haiku 4.5 gets some of them wrong, and thinking was off.
- The inputs come from a generator that knows the spec's edges. Someone without one would miss more.

## Earlier work (searched 2026-12-27)

The idea is old: Knight and Leveson (1986) found that programs written independently by people fail together more often than chance.

- [Valentin et al.](https://arxiv.org/abs/2507.00057) (AAAI 2026) compare answers of the *same* model. They report finding about two thirds of incorrect programs. In what we read, there was no different model as
  checker, no comparison with other tests and no false alarms per answer. (Read: first half; the rest through a summary.)
- [Nogueira et al.](https://arxiv.org/abs/2607.02808) (2026) test twelve models on 224 contest problems: they often fail the same tests, and mixing models helps partly. They compare *which tests fail*, not whether two wrong
  outputs are the same, and measure voting with known answers, not an alarm. (Read: full text.)
- [Ron et al.](https://arxiv.org/abs/2606.20158) (2026) repeat Knight and Leveson with coding agents on one spec: failures coincide, but voting still helps. No alarm is measured. (Read: full text.)

What seems left, and is ours to add: same model against different model *as a check on one answer*, with misses and false alarms side by side, next to tests that don't know the answer either. It was a short search.

## Work and order

1. The user approves this page; it is then fixed, and later changes are dated below.
2. A builder writes the comparison script and its tests, trying it only on the hand-written solutions.
3. A fresh reviewer checks it, then it runs on the saved answers. A second reviewer recomputes the main numbers with their own code.
4. A short report. Merging to `main`, pushing and any post are asked for separately.

## Changes
