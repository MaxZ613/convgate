# What could come next

Ideas of 2026-12-26. **Done since:** number 1 and the free step of number 2, see [gauge.md](gauge.md); the paid step of number 2, see [stronger-models.md](stronger-models.md) and [mistakes-per-solution.md](mistakes-per-solution.md). The rest is neither started nor approved. Each says what problem it answers, what either result would mean, and what
could go wrong. Papers were read through a web reader, some only in part, so check any number before using it.

## 1. Can made-up bugs measure a grader, even if they don't improve it?

**The problem.** Whoever maintains tests wants to know how much slips through. Real wrong solutions are scarce, and made-up bugs are
cheap. We found no detectable gain from *showing* bugs to a grader's author. Using bugs as a *gauge* is another use, and we haven't tested it.

**The test.** For each task, grader and number of inputs we have the share of made-up bugs that pass (set B) and the share of the model's
single mistakes that pass. Does the first predict the second? Does it rank graders in the same order? Is it wrong by much, and in which direction?

| If it predicts well | If it doesn't |
|---|---|
| Score tests on made-up bugs and trust the number roughly, without collecting real failures | A good score on made-up bugs is false comfort for one task, even though the averages here are close (15.7% and 16.9%) |

**Cost.** None: the scores are in `results/`. **Weak points.** 22 tasks are few, and we have already seen the averages, so
this would be exploratory. The method should still be written down before looking task by task. Earlier work on faults made by people found only
weak correlations once the size of the tests is held equal (Papadakis et al. 2018, in [related-work.md](related-work.md)).

## 2. Do the same tests get weaker as models get better?

**The problem.** The hardened grader let through 0.6% of whole solutions with a convention mistake, but 16.9% of single mistakes. Haiku 4.5
made 3.4 mistakes per wrong solution, and a grader needs to notice only one. A better model may leave just one. Then the same tests would
miss a larger share of its wrong solutions, just when people trust it more.

**The test, in two steps.**
- *First, free:* repair the existing solutions down to one, two or three mistakes and see how fast the share that passes falls. This
  shows how much the number of mistakes matters, not that better models behave this way.
- *Then, paid:* collect wrong solutions from models of different strength on the same tasks. Compare mistakes per wrong solution, and the share that passes.

| If tests do get weaker | If they don't |
|---|---|
| A test suite checked against an older model's failures needs checking again for each new model, and scores of strong models are the most inflated | One check of a test suite lasts across models |

**Weak points.** The second step needs tasks that strong models get wrong. In our pilot Haiku 5.5 and Sonnet 5.5 got 1 of 120 wrong on six of
these tasks, so the tasks here won't do. Larger ones, with rules spread over several files, probably would, and building them is most of the
work. For scale, the 240 calls to Haiku 4.5 used about 0.3 million tokens in and 0.4 million out, about $2.30 at list price; the calls are not the main cost.

## 3. Do public benchmarks' tests notice broken conventions?

**The problem.** We tested only graders of our own. People rely on public benchmarks.

**The test.** Take about 20 benchmark tasks that state a convention, break that one convention in the reference solution, and see if the
benchmark's tests notice.

| If they notice | If they don't |
|---|---|
| Conventions are not the weak spot, and effort belongs elsewhere | A list of the kinds that slip through, which a maintainer can fix with a few edge inputs |

**Why it isn't first.** Much of it has been done since we started looking. [TestJack](https://arxiv.org/abs/2610.10619) (October 2026) refuted 34.4%
of 4,487 agent solutions that had passed five benchmarks, with tests for requirements the prompt states. Kim and Tonella
([2612.16085](https://arxiv.org/abs/2612.16085)) found that tests noticed changes to only 39.4% of a spec's clauses.
[ContractEval](https://arxiv.org/abs/2510.12047) covers rules about invalid inputs. What seems left is which *kinds* of convention slip through, a smaller question. It also needs
a download of the benchmark.

## Set aside

- **A third set of authors for the hardening test.** At 20 inputs the difference was +3.0 points (-0.1 to +6.4), against seeing the bugs.
  More authors would narrow that range but hardly change the advice.
- **Training a model against leaky and fixed tests.** It asks whether missed mistakes do harm, which matters most, but it needs a
  training setup. A small study ([2607.11022](https://arxiv.org/abs/2607.11022), one model of 1.5B, 5 seeds) found almost no difference in correctness
  (0.20 points).

## Suggested order

Number 1, then the free step of number 2. Both use data in this repo and call no model. If passing falls steeply with the number of
mistakes, the paid step is worth planning; if not, stop there.
