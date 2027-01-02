# Plan: when two AI answers disagree, can a third one settle it?

*2027-01-01. Asked for by the user. Fixed before any third answer was looked at; later changes are dated at the end.*

[Comparing two answers](second-answer.md) tells you that something is wrong, not which answer. With a different model as the checker, 28% of the right answers were
flagged. We ask what to do next:

1. **Does a third answer settle it, and the right way?**
2. **Is it better to mix models than to ask one model three times?**
3. **Is a third answer better than our hardened tests at choosing between the two?** These check the rules of the spec and don't know the right answer.

## What we use

The saved outputs of [second-answer.md](second-answer.md): 10 answers per task from Haiku 5.5 and 10 from Sonnet 5, on all 24 tasks, on the same 20 inputs and 40 seeds, with the same rule for
when two outputs count as the same. No new answers, runs or paid calls.

## The procedure

1. Draw two answers. If they agree on all 20 inputs, **keep** the first.
2. If they don't, draw a third. Keep whichever of the two agrees with it on all 20. If neither does (or, in a task with a tolerance, both do), **nothing is kept**: a person has to look.

An answer that fails the three worked examples, makes an error or runs out of time agrees with nothing. So the result is one of three: **right answer kept, wrong answer kept, nothing kept.**

- **One model:** all three from the same model. **Mixed:** the first two from different models, the third from either, each half the time.
- Every possible draw is counted, not a sample; no answer is used twice in one draw. Shares are averaged over draws and the two models, then over the 24 tasks. Intervals resample tasks.
- **With tests instead:** if the first two differ, keep the one that passes the worked examples and the hardened tests on the same inputs. If both or neither pass, nothing is kept.

## What is reported

1. **Question 1:** for two different models that disagree, how often the third leads to right, wrong or nothing. Only tasks in which they ever disagree count.
2. **Main comparison, question 2:** mixed minus one model, for *wrong kept* and for *right kept*, always together. "Detected" if the 95% interval excludes 0; called fragile if a sign flip over tasks
   (p < 0.05) disagrees, or if it goes away without `shift_pay` or without any other single task.
3. **Question 3:** the third answer against the tests, on the same first pairs of different models: the same two numbers.
4. **Beside them:** one answer alone that passes the worked examples; stopping after two answers; how many answers are asked for on average; each model by itself; a third from Haiku 4.5; two
   from one model and the third from the other; 5, 50 and 200 inputs.

## What each result would mean

| Result | Meaning |
|---|---|
| Mixed keeps fewer wrong ones and as many right ones | Mix models, and let a third answer decide |
| Mixed keeps fewer wrong ones and fewer right ones | It is a trade: safer, but more is left for a person |
| The third settles few cases | A disagreement needs a person or better tests, not more answers |
| The tests choose as well as a third answer | Where the rules can be written down as tests, they do the job |

We publish whichever way it comes out.

## Limits known in advance

- **Part of it is known.** Two wrong answers of one model agree 59% of the time, and of different models 3%. So we expect one model to keep more wrong answers. How many right ones each way keeps is not known to us.
- The same answers gave us the question, so this is a follow-up, not an independent test.
- 24 tasks, both models from one company, tasks picked because Haiku 4.5 gets some wrong, thinking off, inputs from a generator that knows the spec's edges.
- Two main numbers and three questions, with no correction for asking several.

## Earlier work (searched 2027-01-01, a short search)

Voting over programs is well known, and so is the finding that mixing models helps.

- [Nogueira et al.](https://arxiv.org/abs/2607.02808) compare voting within one model and across models: same-model answers fail together more often, and mixing gets closer to the ideal, though less than halfway. A vote there
  counts tests passed against known answers, so "nobody agrees" can't come up. (Read: about half; the rest through a summary.)
- [Launer et al.](https://arxiv.org/abs/2604.15618) pick the program whose outputs agree most with the others, with one model family, and always return one. (Read through a helper's report on the full text.)
- [Ron et al.](https://arxiv.org/abs/2606.20158): voting among three programs by coding agents still helps, though failures coincide.

We found nobody who asks for a third answer only when two differ, counts "nothing kept" separately, or compares that with tests of the spec's rules.

## Changes

*2027-01-01, after the first results were seen.* The plan's procedure and main comparison are unchanged. Added, and marked "not in the plan" in the report:

- Question 1 also with every disagreement counted once, now given first. The plan didn't fix the weighting, and with every task counted once the third answer looked better. A reviewer pointed this out.
- Question 1 split by whether one or none of the two is right. *(Written before the results were seen.)*
- Mixed against three from Haiku 5.5, against stopping at two different models, and against one model at other numbers of inputs.
- Keeping the first answer that passes the tests, without comparing.
- Everything without the answers that fail the worked examples.
- "Fragile" is also said of a difference that is *not* detected but would be without a single task.
