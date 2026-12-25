# Do tests hardened on made-up bugs catch a model's real mistakes?

*Draft of 2026-12-25. Labels, specs, made-up bugs and graders were written by Claude.*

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

**In short**

1. **Whole solutions: yes.** The hardened graders caught nearly every wrong solution the model wrote. At 20 inputs, a convention
   mistake got past them 0.6% of the time, against 15.7% for made-up bugs in the same tasks.
2. **But not because real mistakes are easier to see.** The model's wrong solutions have 3.4 mistakes each on average, and one is
   enough to be caught. With all other mistakes repaired, a real mistake got past 16.9% of the time, about as often as a made-up bug.
3. **Tuning on made-up bugs didn't beat simply testing the spec's edges.** We found no gain on the model's mistakes. On made-up bugs
   kept aside, testing the edges did better.
4. **Judging without a reference has a price.** On the same inputs, properties let through twice as many single mistakes as a
   reference did.

How often a bug passes at 20 inputs. Set A is what the graders were tuned on, so its numbers are no finding.

| Grader | A, made up, seen | B, made up, kept aside | C, the model's solutions as written | C, each mistake on its own |
|---|---|---|---|---|
| Random | 24.0% | 21.0% (15.5 to 27.1) | 1.1% (under 0.1 to 2.3) | 18.6% (11.5 to 26.7) |
| Edge | 3.0% | 4.2% (2.5 to 6.1) | 0.3% (0.0 to 0.8) | 6.3% (3.3 to 10.1) |
| Targeted | 1.2% | 6.8% (4.1 to 9.9) | 0.1% (0.0 to 0.3) | 8.5% (5.0 to 12.5) |
| Hardened | 3.8% | 15.2% (10.6 to 20.2) | 0.6% (under 0.1 to 1.6) | 16.9% (10.2 to 24.2) |

A and B cover 24 tasks and 164 bugs each. C covers the 22 tasks with a convention mistake, and 192 different ones.

**Set C.** 193 of 240 solutions are wrong, with 665 mistakes. Those are 261 different bugs: 192 break a stated convention, 32 are
slips in logic, and 37 are crashes or answers of the wrong type.

**Main question: hardened on C against B.** On the 22 tasks that have both, 15.1 points fewer convention mistakes of C get through
(10.1 to 20.6). With each mistake on its own, the difference is 1.1 points more (4.2 fewer to 6.9 more), so none was detected. That
comparison is descriptive; the first one was fixed in advance.

**Main comparison: targeted against edge on C.** 0.2 points fewer get through targeted (0.5 fewer to 0.0), so no gain from having seen
made-up bugs was detected. With so few escapes there was little room for one. On their own, 2.1 points more get through targeted
(0.7 fewer to 4.9 more). On B it was 2.6 points more (0.4 to 4.8).

**Why whole solutions are so easy to catch.** This table was added after the scores were seen, and averages over solutions.

| Mistakes in the solution | Solutions | Pass the examples | Pass hardened at 20 inputs, on average | Pass it on at least one seed |
|---|---|---|---|---|
| 1 | 27 | 13 | 6.6% | 3 |
| 2 | 43 | 13 | 0.9% | 3 |
| 3 or more | 123 | 9 | 0.0% | 0 |

A model that makes fewer mistakes per solution would lose this protection. Its mistakes might then be as hard to catch as the
last column of the first table suggests. We didn't test that.

**Right solutions.** No grader rejected any of the 48 kept aside, or any of the model's 47 right ones, on any seed.

**Other cuts.**

- With only the 156 conventions on which all three sortings agree, the answers are the same (hardened on C minus B: -15.4 points;
  targeted minus edge: -0.2).
- Hardened let through 0.1% or less in the 9 tasks of the pilot and 0.9% in the 15 others.
- On B, hardened let through 8.5 points more than targeted (4.9 to 12.7).
- What still gets past hardened on its own is often a rounding rule, inexact arithmetic, or a rule about which of two things comes first.
  12 of the 192 pass it at 200 inputs on every seed, in every solution that has them.

`python -m convgate.tables c` prints all of it, with every mistake that got through.

## What this doesn't show

- **One model family wrote everything.** Claude wrote the specs, bugs and graders, and a Claude model wrote set C. Shared blind
  spots would make the graders look better than they are.
- **One older model, chosen because it fails.** Haiku 5.5 and Sonnet 5.5 made no convention mistake in 180 pilot attempts at 9
  tasks. Results hold for Haiku 4.5 without thinking.
- **Tasks were chosen to provoke mistakes,** so they don't say how often models err in general.
- **"Not detected" isn't "equal".** With 22 tasks, a difference of several points between single real and made-up mistakes could be there.
- **"On its own" is partly made up.** Those copies are the model's code with Claude's repairs.
- **The labels** were made by Claude. Two fresh Claude reviewers sorted the bugs again without seeing the first labels, and agreed with
  each other on 252 of 259. The rule for sorting was written after the first labelling, but before anyone had seen a score on set C. A
  person then answered five questions covering 67 of the 261 bugs, from short descriptions and with Claude's proposals in view, and
  changed one (`labels/checked-by-user.md`).
- **"Wrong" means wrong on 3,000 inputs.** The labellers named some mistakes that these inputs can't show, all in solutions that count
  as wrong anyway. They are in no table. Our rules say the inputs should have been extended, and that wasn't done.
- **Hardening went differently than planned, twice.** The first hardeners also tuned on bugs of their own, so all 24 tasks were
  done again. In the second pass, 15 tasks got one or two rounds more than the stopping rule allows (`docs/hardening/rounds.jsonl`).
- **Some properties add a small case whose answer the spec states.** That is close to a worked example.
- **The split of kinds was random, and some related kinds landed in different sets.** That makes B easier than bugs of a truly
  new sort.
- **Closed folders were a matter of instruction, not locks.** While the edge generators were written, two of the three authors
  saw names of pilot files in a shared folder. By their reports they opened none. The author of one random generator
  (`window_top`) had already read a list of mistakes for that task.
- **Sets A and B ran on Python 3.15 on the PC, set C on 3.13 in a container,** because code from a model isn't run on the PC directly.
- **A few rejections were for time, not for a wrong answer:** six solutions of `port_rules` and `room_bookings` ran over 5 seconds on some
  seeds, also when tried again.

## Earlier work

`docs/related-work.md` has the list. Whether made-up bugs stand in for real ones is an old question with mixed answers, and recent
papers ask it for code written by models. We didn't find one that freezes a hardened grader and then compares its misses on
made-up bugs and on a model's own mistakes for the same tasks, or one about stated conventions in particular.

## Run it again

The tables come from saved scores, with no model calls:

    python -m convgate.tables a_hardening_seeds      # set A
    python -m convgate.tables b                      # set B
    python -m convgate.tables c                      # set C

`python -m convgate.score b` (or `c`, `c_own`) scores a set again. The last two need Docker and take hours. The model's replies are in
`tasks/<task>/attempts/c/`.
