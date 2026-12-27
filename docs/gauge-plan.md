# Plan: made-up bugs as a gauge, and mistakes stacked up

Written on 2026-12-26, before any of the numbers below were computed. The user chose these two from [next-steps.md](next-steps.md). Both use
saved scores only: no new graders, bugs or calls to a model. Later changes are dated at the bottom.

**Not blind.** We had already seen every average over tasks, how many tasks went up or down, and lists of the single mistakes that get
through. We had not compared made-up and real task by task. So this is exploratory, with a method fixed beforehand.

## Part 1: do made-up bugs tell how leaky a grader is?

For a task and a grader, **the gauge** is the share of set B (7 made-up bugs, 5 in two tasks) that passes, and **the truth** is the share of the
model's convention mistakes, each on its own, that passes. Both are averaged as in `rules.md` section 5. 22 tasks have both. Main size: 20 inputs.

**1a. Which tasks have leaky tests?** For each of the four graders `random`, `edge`, `targeted` and `hardened`: the rank correlation (Spearman, ties share
their mean rank) of gauge and truth over the 22 tasks. The result is the mean of the four.

**1b. Which of two graders is better?** Each task has four property graders by different authors on the frozen edge inputs plus their own changed copies (with
and without bugs, first and second set, after review). Of the pairs in a task that differ in both gauge and truth, the share that the gauge puts in the right
order, pairs pooled over tasks. A coin gets 50%.

**How it is read.** 95% intervals resample tasks. The gauge *works* for 1a if the interval excludes 0, and for 1b if it excludes 50%, on the good side. Otherwise
we say "not detected". The two answers are given separately.

**Also reported, descriptive:**
- How far off the gauge is: the mean of |gauge - truth|, beside the error of guessing the mean truth of the other tasks.
- How well *real* mistakes would do as a gauge: each task's real mistakes are split in two halves at random, 200 times, and one half predicts the other.
  Made-up bugs, cut to the same number, predict the same half. If real mistakes do no better, noise is the limit and not the made-up bugs.
- Tasks where the gauge says under 5% and the truth is over 20% ("false comfort"), by name.
- The other sizes.

## Part 2: how fast does passing fall as mistakes add up?

**Method.** A solution with several mistakes is caught when any one of them is. On the same seed all copies of an attempt meet the same inputs, so the place where a pair would
be caught is the earlier of the two places saved for the single mistakes. So no new code has to run.

- **Attempts used:** those with at least three convention mistakes that were scored on their own, the same attempts for 1, 2 and 3 mistakes. For each number, every
  combination, averaged over combinations, attempts and then tasks.
- **Main result:** the share that passes the hardened grader at 20 inputs with one, two and three mistakes, and the ratios of two to one and three to one.
  More mistakes can only lower it here, so the question is by how much. We call the fall *steep* if the ratio of two to one is under one half, its interval too.
- **Is the shortcut right?** For attempts all of whose mistakes are convention mistakes scored on their own, compare the predicted verdict with the
  verdict on the whole solution, seed by seed. Mistakes can hide each other, so some differences are expected. If over 5% of the verdicts differ, the result is only a rough guide.

**What it can't show.** Which mistakes a better model makes. If its mistakes are also harder to notice, or easier, the numbers move.

## Changes

- 2026-12-26, after the first run: the shortcut of part 2 is also checked on solutions with two or more mistakes that get past the examples, and the pairs that
  the gauge can't tell apart are counted.
- 2026-12-26, after a fresh review: rates are rounded before ranking, so equal ones tie (this moves two correlations by 0.01). Added: part 1 without made-up bugs
  and real mistakes that are the same, tasks counted equally, pairs by kind of author, an interval for the two halves, and part 2 with only the mistakes that
  get past the examples. None of these replaces a main result.
