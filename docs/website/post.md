<!--
title: Do tests hardened on made-up bugs catch a model's real mistakes?
summary: I had five kinds of graders check 240 solutions by an older model. Nearly all the wrong ones were caught, but probably because each had several mistakes. One at a time, real mistakes slipped through about as often as made-up ones.
tags: evaluation, benchmarks
date: 2026-12-25
-->

A coding task often states a convention: a window includes its start but not its end, days are in UTC, an exact half is rounded up. A solution can get this wrong and still look right. I call that a *convention mistake*, and I wanted to know whether graders, the automatic tests that accept or reject solutions, notice.

One way to improve a grader is to *harden* it: write some wrong solutions on purpose, see which ones it accepts, and strengthen it until it rejects them. But those bugs are made up. Does a grader hardened this way also catch the mistakes a model really makes?

I set the question, made the main decisions and checked a sample of the labels. Claude, Anthropic's AI model, wrote the tasks, made-up bugs, graders and labels, and drafted this text. So "we" below means the two of us.

## In short

We wrote 24 small coding tasks and five graders for each. Then we asked an older model, Claude Haiku 4.5, to solve each task 10 times. 193 of its 240 solutions were wrong. The percentages here are for graders that try 20 generated inputs on top of three worked examples.

1. **Nearly all of the model's wrong solutions were caught, by simple graders too.** The three examples alone rejected 158 of the 193. A solution with a convention mistake got past the hardened grader 0.6% of the time, and past one that just tries random inputs 1.1%. So hardening works on these solutions, but they don't show that it was needed.
2. **A single real mistake is much harder to catch.** The wrong solutions have 3.4 mistakes each on average, and a grader only has to notice one. When all the others were repaired, the convention mistake that was left got past the hardened grader 16.9% of the time. For made-up bugs it had never met, in the same tasks, it was 15.7%. We found no difference between the two, but one of several points either way is possible.
3. **Seeing made-up bugs first gave no gain that we could detect.** Inputs aimed at the edges of the spec's rules, written without seeing any bug, did about as well as inputs written after studying bugs. The comparison isn't clean, because the second grader had fewer truly new inputs.
4. **Knowing the right answer catches more than checking general properties.** On the same inputs, a grader that knows the answer let through 8.5% of the single mistakes. One that only checks facts such as "the totals must add up" let through 16.9%.

No grader rejected a right solution. The main limits: one older model, tasks chosen to provoke mistakes, and no version of the property checks from before hardening, so we can't say how much hardening itself helped.

## What we did

### The tasks

Each task has a spec that states every rule, and asks for one Python function. In one of them, the function gets a list of events and must give the keys with the largest totals in each time window. The spec says that a window includes its start and excludes its end.

A wrong solution might count an event at the exact end of a window in that window too. Take windows of 10 seconds from 0, and an event at second 10. It belongs only to the second window, but the wrong solution counts it in both. The task's three examples have no event at such a moment, so this solution passes all of them.

To decide what is really right or wrong, each task has a truth check: 3,000 inputs that no grader sees, with answers worked out by two independently written references.

### The wrong solutions

| Set | What it is | Used for |
|---|---|---|
| A | 164 made-up bugs, one mistake each | shown to whoever hardened the graders |
| B | 164 made-up bugs of other kinds, one mistake each | kept aside, to test the finished graders |
| C | the wrong ones of 240 solutions by Claude Haiku 4.5, given only the spec | kept aside, to test the finished graders on real mistakes |

The graders were frozen before any of them met set B or C.

### What a grader does

A grader runs a solution on some inputs and judges each output. **One bad output is enough to reject the solution.** If it finds none, the solution passes. So a wrong solution passes when no input happens to trigger its mistake, or when one does but the grader can't tell that the output is wrong.

Every grader starts with the same three examples. All but the first then add generated inputs, which are more chances to trigger a mistake that the examples miss.

<!-- DIAGRAM: flow
title: How a grader judges one solution
1. Solution | One Python function, right or wrong
2. Three examples | Compared with the right answer
3. Added inputs | Random, aimed at the spec's edges, or aimed at known bugs
4. Judge each output | Against the right answer, or against properties
5. Passes | No output was rejected
Branch: from 2 and from 4 to "Rejected" | One bad output is enough
Caption: "The naive grader stops after the three examples. The other four differ in the added inputs and in how they judge." -->

| Grader | Which inputs it adds | How it judges their outputs | Whoever wrote it saw |
|---|---|---|---|
| Naive | none | – | the spec |
| Random | ordinary random inputs | compares with the right answer | the spec |
| Edge | inputs aimed at the edges the spec names | compares with the right answer | the spec |
| Targeted | inputs aimed at mistakes | compares with the right answer | the spec, set A, two right solutions and the reference |
| Hardened | exactly the same inputs as targeted | checks properties, without the right answer | the same, but its properties may not use the reference |

A **property** is something that must hold for any right answer: the list is sorted, a total is conserved, or the output changes in a known way when the input does. In the window task, adding an event at the exact end of the last window must change nothing. The wrong solution above fails that.

To see how the output changes, the hardened grader also runs changed copies of its inputs, and targeted gets the same copies. So of their first 20 inputs, about 5 are new and the rest are changed copies. Random and edge get 20 new ones.

### How we measured

**Passing "at 20 inputs"** means that a solution got through the three examples and the first 20 added inputs without being rejected. The inputs are random, so a mistake can slip through with one draw and be caught with another. We drew them 40 times for each solution. The window mistake above passes random in 6 of the 40 draws (15%), and edge in none. We average this over a task's bugs and then over tasks. Lower is better, and the ranges in brackets are 95% intervals.

## Results

The model's 193 wrong solutions hold 665 mistakes. Those are 261 different bugs, as several solutions can make the same one: 192 break a stated convention, 32 are slips in logic, and 37 are crashes or answers of the wrong type.

This is how often a mistake gets past each grader at 20 inputs. The C columns cover the 192 convention mistakes, in 22 tasks. Set A is left out, because the graders were tuned on it.

| Grader | B: made up, kept aside | C: the model's solutions as written | C: each mistake on its own |
|---|---|---|---|
| Naive (examples only) | 52.1% (45.6 to 58.8) | 12.2% (4.8 to 21.3) | 49.3% (38.1 to 60.4) |
| Random | 21.0% (15.5 to 27.1) | 1.1% (under 0.1 to 2.3) | 18.6% (11.5 to 26.7) |
| Edge | 4.2% (2.5 to 6.1) | 0.3% (0.0 to 0.8) | 6.3% (3.3 to 10.1) |
| Targeted | 6.8% (4.1 to 9.9) | 0.1% (0.0 to 0.3) | 8.5% (5.0 to 12.5) |
| Hardened | 15.2% (10.6 to 20.2) | 0.6% (under 0.1 to 1.6) | 16.9% (10.2 to 24.2) |

"On its own" means the model's code with all its other mistakes repaired, so the grader has to catch that one mistake. That is the column to hold against B, where each bug also stands alone.

### Does the hardened grader catch real mistakes as well as made-up ones?

This was the main question, fixed in advance. On the 22 tasks that have both, 0.6% get through on C as written and 15.7% on B, so 15.1 points fewer (10.1 to 20.6).

With each mistake on its own, a comparison that is only descriptive, 1.1 points more get through on C than on B (4.2 fewer to 6.9 more). So the advantage on real solutions disappears when their mistakes are taken one at a time. The number of mistakes in a solution points the same way:

| Mistakes in the solution | Solutions | Pass the examples | Pass hardened at 20 inputs, on average |
|---|---|---|---|
| 1 | 27 | 13 | 6.6% |
| 2 | 43 | 13 | 0.9% |
| 3 or more | 123 | 9 | 0.0% |

We added this table after seeing the scores, and the groups also differ in their tasks. Still, a model that makes fewer mistakes per solution might lose some of this protection. We didn't test one.

### Does seeing made-up bugs help?

We compared targeted with edge on C as written, also fixed in advance. 0.2 points fewer get through targeted (0.5 fewer to 0.0), so we detected no difference. With so few escapes there was little room for one.

On single mistakes, targeted lets 2.1 points more through at 20 inputs (0.7 fewer to 4.9 more), but it has only about 5 new inputs against edge's 20. Which looks better depends on how you count inputs, and we can't show a gain from seeing bugs.

### What does it cost not to know the right answer?

To compare with the right answer, you need a solution you already trust. Often there is none, and then a grader can only check properties. Targeted and hardened run the same inputs, so only the judging differs.

<!-- CHART: bar
title: Single real mistakes that get past each grader at 20 inputs
max: 100 | unit: % | interval: 95% interval, resampling tasks
label,value,low,high
Naive,49.3,38.1,60.4
Random,18.6,11.5,26.7
Edge,6.3,3.3,10.1
Targeted,8.5,5.0,12.5
Hardened,16.9,10.2,24.2
Caption: "Lower is better. Targeted and hardened try the same inputs, but only targeted knows the right answer." -->

Hardened lets through 8.4 points more of the single real mistakes (4.1 to 13.7), about twice as many. An output can be wrong and still look reasonable. In a grade book task, an exact half is rounded up, so 862.5 must become 863. Some of the model's solutions gave 862. Next to the right answer, that is plainly wrong. Without it, 862 looks like any other result. On its own, this mistake got past targeted 4.4% of the time and past hardened 83.1%.

If you have a trusted solution, compare with it. Without one, properties still help, but passing them is weaker evidence that a solution is right.

### What more inputs do

The same measure for single real mistakes, at other numbers of added inputs:

| Grader | 5 inputs | 20 | 50 | 200 |
|---|---|---|---|---|
| Random | 28.5% | 18.6% | 14.1% | 9.6% |
| Edge | 19.2% | 6.3% | 2.5% | 0.5% |
| Targeted | 19.3% | 8.5% | 4.6% | 2.4% |
| Hardened | 27.5% | 16.9% | 12.8% | 10.3% |

More inputs help every grader, but hardened levels off, because some wrong answers break none of its properties. 12 of the 192 mistakes pass it at 200 inputs in every draw.

### Do graders reject right solutions?

No. No grader rejected any of 48 right solutions kept aside, or any of the model's 47 right ones, in any draw.

## What this doesn't show

- **That hardening improved anything.** We have no property checks written before seeing made-up bugs, so we can't say what seeing them added. Each grader of a task also has a single author, so differences between graders include differences between authors.
- **How other models do.** We tested one older model, chosen because it makes mistakes. In small pilots, the newer Haiku 5.5 and Sonnet 5.5 got 1 of 180 solutions wrong, so there was nothing to study. The first plan was to stop in that case, and I changed it.
- **How often models make mistakes in general.** The tasks were chosen to provoke them.
- **That real and made-up mistakes are equally hard to catch.** We found no difference, but with 22 tasks a difference of several points could be there.
- **Independence.** Claude wrote the specs, bugs and graders, and a Claude model wrote the solutions. Shared blind spots would make the graders look better than they are. Authors were kept apart by instruction, not by locks.

Some details also matter for how far to trust the numbers:

- The single mistakes are partly made up: they are the model's code with Claude's repairs.
- Two Claude reviewers agreed with each other on 252 of the 259 bugs they sorted; splitting three of them and merging one afterwards gave the 261 here. I answered five questions covering 67 of the 261 bugs, with Claude's proposals in view, and changed one.
- "Wrong" means wrong on the 3,000 truth inputs. A few known mistakes never show on them. All are in solutions that count as wrong anyway, but they are in no table. Our own rules asked for more inputs in that case. We added them later, in December 2026, for 15 of the 24 tasks: no solution of this model changed from right to wrong, and a few of the known mistakes still don't show.
- Hardening was done twice, because the first time the authors also used bugs of their own. The second time, 15 of the 24 tasks got one or two rounds more than our stopping rule allowed.
- Some made-up bugs in set B are related to bugs in set A, which makes B easier than bugs of a truly new sort.
- Some properties add a small case whose answer the spec states directly, which is close to a worked example.
- After set B was first scored, and before any score on the model's solutions, we fixed two problems in the scoring code and scored again. The numbers here are the second ones.

## Earlier work

Whether made-up bugs can stand in for real ones is an old question with mixed answers. [Just et al. (2014)](https://homes.cs.washington.edu/~mernst/pubs/mutation-effectiveness-fse2014-abstract.html) found that tests which catch more made-up bugs also catch more real ones. [Papadakis et al. (2018)](https://doi.org/10.1145/3180155.3180183) found that link to be weak once the size of the test suite is taken into account.

Recent papers ask about code written by models:

- [Hamidi et al. (2026)](https://arxiv.org/abs/2609.09315) found that choosing tests by how many made-up bugs they catch gave no clear gain on 6,066 real faults of five models.
- [EvalPlus (2023)](https://arxiv.org/abs/2305.01210) added many tests to a known benchmark, and models' scores fell. When the tests were cut down again, those kept for catching real wrong solutions were stricter for GPT-4 than those kept for catching made-up bugs.
- [SWE-ABS](https://arxiv.org/abs/2603.00520) and [Li et al.](https://arxiv.org/abs/2604.01518) (both 2026) strengthened tests with made-up bugs and then rejected models' solutions that had passed before.
- [Kim and Tonella (2026)](https://arxiv.org/abs/2612.16085) changed clauses of written specs. On average, tests noticed the change for only 39.4% of a task's clauses.

On checking without the right answer, [Liu et al. (2014)](https://doi.org/10.1109/TSE.2013.46) found that a few varied properties of the kind "change the input, and the output must change like this" did about as well as knowing the answer. Ours did clearly worse, on other programs and mistakes.

We didn't find a study that freezes a hardened grader and compares its misses on made-up bugs and on a model's own mistakes for the same tasks, that tests a model's mistakes one at a time, or that is about stated conventions in particular. It was a short search, and several of the papers were read only in part or as abstracts, so such a study may exist.
