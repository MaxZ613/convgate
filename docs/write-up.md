# Do tests hardened on made-up bugs catch a model's real mistakes?

*Draft of 2026-12-25. Everything marked [C] waits for set C. Labels, specs, made-up bugs and graders were written by Claude.*

## The question

A task states a convention: a window that includes its start but not its end, days in UTC, a payment that takes what is left. A
solution gets it wrong but looks right. Does the grader notice? And if a grader is made stronger with made-up bugs, does it also
catch the mistakes a model really makes?

## What we did

- **24 tasks.** Each has a spec that states every rule, one Python function to write, four right solutions written
  differently, and a truth check: 3,000 inputs and two independent references. No grader sees them.
- **Three sets of wrong solutions.** For each task we listed the kinds of mistake one could make and drew at random which
  kinds go to set A and which to set B: 164 made-up bugs each. Set C is what `claude-haiku-4-5-20251001` wrote when given only
  the spec, 10 attempts per task.
- **Five graders per task.** All start with a few examples, and all but the first add 5, 20, 50 or 200 generated inputs.

| Grader | Inputs | Judged by | Whoever wrote it saw |
|---|---|---|---|
| Naive | examples only | reference | the spec |
| Random | plain random | reference | the spec |
| Edge | aimed at the spec's edges | reference | the spec |
| Targeted | aimed at mistakes | reference | the spec and set A |
| Hardened | the same as targeted | properties, no reference | the spec and set A |

- **A property** may state facts about the output, totals that must be conserved, or how the output must change when the
  input is changed in a known way. It may not work out the answer. A fresh reviewer read 560 of them and struck 12.
- **Order.** Graders were frozen before any of them met set B, set C or the right solutions kept aside.
- **Measure.** A bug's escape rate is the share of 40 random seeds on which it passes, averaged over a task's bugs and then
  over tasks. Intervals resample whole tasks.

## Results

Set A is what the graders were tuned on, so its numbers are no finding.

| Passes at 20 inputs | A | B | C |
|---|---|---|---|
| Random | 24.0% | 21.0% (15.5 to 27.1) | [C] |
| Edge | 3.0% | 4.2% (2.5 to 6.1) | [C] |
| Targeted | 1.2% | 6.8% (4.1 to 9.9) | [C] |
| Hardened | 3.8% | 15.2% (10.6 to 20.2) | [C] |

- No grader rejected any of the 48 right solutions kept aside, on any seed.
- On B, targeted let through 2.6 points more than edge (0.4 to 4.8). Hardened let through 8.5 points more than targeted, on the
  same inputs (4.9 to 12.7).
- **Set C:** 193 of 240 solutions are wrong. [C: main question, main comparison, mistakes on their own, pilot tasks apart]
- **Labels, before the person's check:** 261 different bugs, each shown by a repair that makes the solution right. 191 break a
  stated convention, 33 are slips in logic, and 37 are crashes or answers of the wrong type.

## What this doesn't show

- **One model family wrote everything.** Claude wrote the specs, bugs and graders, and a Claude model wrote set C. Shared blind
  spots would make the graders look better than they are.
- **One older model, chosen because it fails.** Haiku 5.5 and Sonnet 5.5 made no convention mistake in 180 pilot attempts at 9
  tasks. Results hold for Haiku 4.5 without thinking.
- **Tasks were chosen to provoke mistakes,** so they don't say how often models err in general.
- **Hardening went differently than planned, twice.** The first hardeners also tuned on bugs of their own, so all 24 tasks were
  done again. In the second pass, 15 tasks got one or two rounds more than the stopping rule allows, which can only have helped the
  targeted and hardened graders at small numbers of inputs.
- **Some properties add a small case whose answer the spec states.** That is close to a worked example.
- **The split of kinds was random, and some related kinds landed in different sets.** That makes B easier than bugs of a truly
  new sort.
- **Closed folders were a matter of instruction, not locks.** While the edge generators were written, two of the three authors
  saw names of pilot files in a shared folder. By their reports they opened none.
- **The labels of set C** are proposals by Claude. [C: what the person checked and changed] Two fresh Claude reviewers sorted the
  bugs again without seeing the first labels. They agreed with each other on 252 of 259, and all three on 212. The common rule for
  sorting was written after the first labelling, but before anyone had seen a score on set C. The main results are also given for
  only the bugs on which all three agree.
- **"Wrong" means wrong on 3,000 inputs.** Some mistakes in set C can't show there, such as rounding beyond 28 digits. Solutions
  that have only such mistakes count as right.
- **Easy mistakes hide hard ones.** A solution with several mistakes is caught by the first that shows. So each mistake is also
  scored on its own, in a copy with the others repaired. Those copies are partly Claude's work.
- **Sets A and B ran on Python 3.15 on the PC, set C on 3.13 in a container,** because code from a model isn't run on the PC directly.

## Earlier work

`docs/related-work.md` has the list. Whether made-up bugs stand in for real ones is an old question with mixed answers, and recent
papers ask it for code written by models. We didn't find one that freezes a hardened grader and then compares its misses on
made-up bugs and on a model's own mistakes for the same tasks, or one about stated conventions in particular.

## Run it again

[C: one command per table]
