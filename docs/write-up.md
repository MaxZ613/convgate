# Do tests hardened on made-up bugs catch a model's real mistakes?

*Draft of 2026-12-26. Labels, specs, made-up bugs and graders were written by Claude.*

## The question

A coding task often states a convention: a window includes its start but not its end, days are in UTC, an exact half is rounded up. A
solution can get this wrong and still look right. We call that a *convention mistake*. Does the
grader, the automatic test that accepts or rejects solutions, notice?

One way to improve a grader is to *harden* it: write some wrong solutions on purpose, see which ones it accepts, and strengthen it
until it rejects them. But those bugs are made up. Does a grader hardened this way also catch the mistakes a model really makes?

## In short

We wrote 24 small coding tasks and five graders for each, from three worked examples to a hardened grader. Then we asked an older model,
Haiku 4.5, to solve each task 10 times, and counted how often its wrong solutions were accepted. 193 of its 240 solutions were wrong.
The percentages below are for graders that try 20 generated inputs on top of the examples. All of the graders, and the three sets of wrong
solutions, are described under "What we did".

1. **Nearly all of the model's wrong solutions were caught, even with plain random inputs.** The three examples alone rejected 158 of the 193. A
   solution with a convention mistake was accepted 0.6% of the time by the hardened grader, and 1.1% by one that just tries random
   inputs. *What it means:* the hardened grader does catch this model's wrong solutions, but these don't show that hardening was
   needed.
2. **A single real mistake is much harder to catch.** The wrong solutions have 3.4 mistakes each on average, crashes and logic slips
   included, and a grader only has to notice one. We made copies with all mistakes but one repaired. The convention mistake that was
   left got past the hardened grader 16.9% of the time. For made-up bugs that this grader had never met, in the same 22 tasks, it was
   15.7%. *What it means:* the model's solutions were probably easy to reject because they had several
   mistakes, not because each was obvious. We found no difference between real and made-up mistakes one at a time, but a real
   difference of a few points, either way, could still be hidden.
3. **Seeing made-up bugs first gave no gain that we could detect.** Test inputs aimed at the edges of the spec's rules, written without
   seeing any bug, did about as well as inputs written after studying bugs, and slightly better on the made-up
   bugs. *What it means:* careful reading of the spec may be enough to choose inputs. The comparison isn't clean, though: of the 20 inputs written after studying bugs, only about
   5 are new, and the rest are changed copies of those.
4. **Checking against the right answer catches more than checking general properties.** The hardened grader doesn't know the right answer.
   It checks facts such as "the totals must add up". On the same inputs it let through 16.9% of the single mistakes, against 8.5% for
   a grader that does know the answer. *What it means:* if you have a trusted solution to compare with, use it. Properties are for
   when you don't.

No grader rejected a right solution. The main limits: one older model, tasks chosen to provoke mistakes, and no version of the
property checks from before hardening, so this study can't say how much hardening itself helped. We tested part of that afterwards,
namely whether seeing the bugs helps, and detected no benefit: see the follow-up near the end.

## What we did

### The tasks

Each of the 24 tasks has a spec that states every rule, and asks for one Python function. In `window_top`, for example, the function gets
a list of events and must give the keys with the largest totals in each time window. The spec says that a window includes its start and
excludes its end.

A wrong solution might count an event at the exact end of a window in that window too. Take windows of 10 seconds from 0, and an event at
second 10. It belongs only to the second window, but the wrong solution counts it in both. The three examples have no event at such a
moment, so this solution passes all of them.

To decide what is really right or wrong, each task has a **truth check**: 3,000 inputs, with the answers worked out by two independently
written references. No grader sees these inputs. Each task also has four right solutions, written differently: two that
whoever hardened the graders could use, and two kept aside to see whether graders reject right work.

### The wrong solutions

| Set | What it is | Used for |
|---|---|---|
| A | 164 made-up bugs, one mistake each | shown to whoever hardened the graders |
| B | 164 made-up bugs of other kinds, one mistake each | kept aside, to test the finished graders |
| C | the wrong ones of 240 solutions by `claude-haiku-4-5-20251001`, given only the spec, 10 per task | kept aside, to test the finished graders on real mistakes |

For A and B we listed the kinds of mistake one could make in each task, and drew at random which kinds go to which set. All 240 replies of
the model held usable code.

### What a grader does

A grader runs a solution on some inputs and judges each output. **One bad output is enough to reject the solution.** If it finds none, the
solution passes. So a wrong solution passes when no input happens to trigger its mistake, or when one does but the grader can't tell that
the output is wrong.

Every grader starts with the same three worked examples from the task, compared with the right answer. All but the naive one then add generated inputs. **The added inputs
are more chances to trigger a mistake that the examples miss.** The graders differ in how those inputs are chosen and how the outputs are
judged:

| Grader | Which inputs it adds | How it judges their outputs | Whoever wrote it saw |
|---|---|---|---|
| Naive | none, only the three examples | compares with the right answer | the spec |
| Random | ordinary random inputs, not aimed at anything | compares with the right answer | the spec |
| Edge | inputs aimed at the edges the spec names, such as an event at the exact end of a window | compares with the right answer | the spec |
| Targeted | inputs aimed at the mistakes seen in set A | compares with the right answer | the spec, set A, two right solutions, and the reference (the trusted answer) |
| Hardened | exactly the same inputs as targeted | checks properties, without the right answer | the same, but its properties may not use the reference |

- **Comparing with the right answer** uses a trusted reference. Where the spec leaves a choice open, such as the order of ties, every
  allowed answer is accepted.
- **A property** is something that must hold for any right answer. It may be a fact about the output (the list is sorted), a total
  that must be conserved, or how the output must change when the input is changed in a known way. In `window_top`, adding an event
  at the exact end of the last window must change nothing. The wrong solution above fails that. A property may not work out the
  answer. A fresh reviewer read 560 of them and struck 12.
- **Changed inputs count as inputs.** To see how the output changes, the hardened grader also runs changed copies of its inputs, and
  targeted gets the same copies. So of their first 20 inputs, 4.9 are new on average and the rest are changed copies. Random and
  edge get 20 new ones.

These five allow three comparisons. Edge against random shows what aiming at the spec's edges adds. Targeted against edge shows what seeing
made-up bugs adds. Hardened against targeted shows what it costs not to know the right answer.

### How we measured

- **Passing "at 20 inputs"** means that a solution got through the three examples and the first 20 added inputs without being rejected.
  We also measured at 5, 50 and 200.
- **The percentages** say how often that happens. The inputs are random, so a mistake can slip through with one draw and be caught with
  another. We drew them 40 times for each solution. The `window_top` mistake above passes random at 20 inputs in 6 of the 40 draws
  (15%), and edge in none. We average this over a task's bugs and then over tasks, so each task counts equally. Lower is
  better.
- **The ranges in brackets** are 95% intervals. They show how much a number could move with another choice of similar tasks.

### Labels and order

- **Labels.** Claude found each mistake in set C and proved it with a repair. It is a *convention* mistake if the wrong behaviour can be told
  as another rule for something the spec states, *logic* if not, and a *crash* if the code stops, hangs or gives the wrong type of
  answer. Two fresh Claude reviewers sorted the bugs again, and a person checked a sample.
- **Order.** Graders were frozen before any of them met set B, set C or the right solutions kept aside. Set C was scored before the
  labels were settled, but into files that nobody opened until the person had checked them (`docs/sealed.md`).

## Results

### What the model got wrong

193 of 240 solutions are wrong, with 665 mistakes. (Truth inputs added on 2026-12-28 and 29 changed none of these 240 verdicts, but showed ten more mistakes: three in `room_bookings`, six in `grade_book`, one in `uptime_report`. They are in
none of the tables here, and 24 versions with a "single" mistake hold one of them as well; see [answer-key.md](answer-key.md).) Those are 261 different bugs: 192 break a stated convention, 32 are slips in logic, and
37 are crashes or answers of the wrong type. There are fewer bugs than mistakes because several solutions can make the same one.

### How often a mistake gets past each grader at 20 inputs

Each number is an average over mistakes and then over tasks. The C columns cover convention mistakes only: 192 different ones, in 22
tasks. The model made none in the other two.

| Grader | A: made up, seen | B: made up, kept aside | C: the model's solutions as written | C: each mistake on its own |
|---|---|---|---|---|
| Naive (examples only) | 57.5% | 52.1% (45.6 to 58.8) | 12.2% (4.8 to 21.3) | 49.3% (38.1 to 60.4) |
| Random | 24.0% | 21.0% (15.5 to 27.1) | 1.1% (under 0.1 to 2.3) | 18.6% (11.5 to 26.7) |
| Edge | 3.0% | 4.2% (2.5 to 6.1) | 0.3% (0.0 to 0.8) | 6.3% (3.3 to 10.1) |
| Targeted | 1.2% | 6.8% (4.1 to 9.9) | 0.1% (0.0 to 0.3) | 8.5% (5.0 to 12.5) |
| Hardened | 3.8% | 15.2% (10.6 to 20.2) | 0.6% (under 0.1 to 1.6) | 16.9% (10.2 to 24.2) |

How to read it: the 15.2% for hardened on B says that a made-up bug it had never met got past it in about 15 of 100 tries.

- **A** is no finding. Targeted and hardened were tuned on these bugs, with these same draws.
- **B** is the fair test on made-up bugs. A and B cover all 24 tasks. The examples alone reject 69 of the 164 bugs in A and 78 in B.
- **C as written** is the model's code unchanged. A mistake here often comes with others, and the solution is rejected as soon as any of them
  shows.
- **C on its own** is the same code with all its other mistakes repaired, so the grader has to catch that one mistake. This is the column
  to hold against B, where each bug also stands alone.

Because of the averaging, these are not plain shares of solutions. The examples alone let through 35 of the 193 wrong solutions, or 18%,
while their average in the C column is 12.2%.

### What more inputs do

The same measure at other numbers of added inputs, for single mistakes:

| Grader | B: 5 inputs | 20 | 50 | 200 | C on its own: 5 inputs | 20 | 50 | 200 |
|---|---|---|---|---|---|---|---|---|
| Random | 31.7% | 21.0% | 15.5% | 10.9% | 28.5% | 18.6% | 14.1% | 9.6% |
| Edge | 16.6% | 4.2% | 0.9% | 0 | 19.2% | 6.3% | 2.5% | 0.5% |
| Targeted | 18.1% | 6.8% | 2.7% | 0.5% | 19.3% | 8.5% | 4.6% | 2.4% |
| Hardened | 27.7% | 15.2% | 10.3% | 7.4% | 27.5% | 16.9% | 12.8% | 10.3% |

With no added inputs, the examples alone let through 52.1% of B and 49.3% of C on its own. More inputs help every grader, but not equally.
With aimed inputs and the right answer, few mistakes are left at 200. Random keeps missing cases that rarely come up by chance. Hardened
levels off for another reason: it gets the same inputs as targeted, but some wrong answers break none of its properties. 12 of the
192 real mistakes, each on its own, pass it at 200 inputs in every draw. Examples: a night extra dropped on holidays, a book still
out that is never overdue, a monthly series that ends at the first month without its day.

### Does the hardened grader catch real mistakes as well as made-up ones?

This was the main question, fixed in advance: hardened on C as written against B. On the 22 tasks that have both, 0.6% get through on C
and 15.7% on B, so 15.1 points fewer (10.1 to 20.6). The 15.2% in the table above is B over all 24 tasks.

With each mistake on its own, a comparison that is only descriptive, 1.1 points more get through on C than on B (4.2 fewer to 6.9 more). It is
higher in 7 tasks and lower in 14. So the advantage on real solutions disappears when their mistakes are taken one at a time.

The number of mistakes in a solution points the same way. This table was added after the scores were seen, and averages over solutions:

| Mistakes in the solution | Solutions | Pass the examples | Pass hardened at 20 inputs, on average | Pass it in at least one of 40 draws |
|---|---|---|---|---|
| 1 | 27 | 13 | 6.6% | 3 |
| 2 | 43 | 13 | 0.9% | 3 |
| 3 or more | 123 | 9 | 0.0% | 0 |

A model that makes fewer mistakes per solution might lose some of this protection. We didn't test another model, and these groups also
differ in their tasks.

### Does seeing made-up bugs help?

This was the main comparison, fixed in advance: targeted against edge on C as written. 0.2 points fewer get through targeted (0.5 fewer to
0.0), so no difference was detected. With so few escapes there was little room for one.

Single mistakes leave more room. There, targeted lets slightly more through at 20 inputs, but it has only about 5 new inputs against
edge's 20. At 50 inputs, about 12 of them new, it lets slightly fewer through than edge at 20. That isn't clean either, as targeted then
has more inputs in all. So which looks better depends on how inputs are counted, and we can't show a gain from seeing bugs.

### What does it cost not to know the right answer?

To compare with the right answer, you need a solution you already trust. Often there is none, and then a grader can only check properties:
things that hold for any right answer. This section asks how many more mistakes slip through that way.

Targeted and hardened make this a direct test. They run the same inputs, and only the judging differs: targeted compares each output with
the right answer, hardened checks properties.

| Mistakes that get through at 20 inputs | Targeted: knows the right answer | Hardened: checks properties | Difference in points |
|---|---|---|---|
| B, made up | 6.8% | 15.2% | 8.5 (4.9 to 12.7) |
| C, each mistake on its own | 8.5% | 16.9% | 8.4 (4.1 to 13.7) |

So without the right answer, about twice as many mistakes get through.

**Why?** An output can be wrong and still look reasonable. In `grade_book`, results are in tenths of a percent, and an exact half is
rounded up, so 862.5 must become 863. Some of the model's solutions rounded a half to the nearest even number and gave 862. Next to the
right answer, that is plainly wrong. Without it, 862 looks like any other result. On its own, this mistake got past targeted 4.4% of
the time and past hardened 83.1%.

**Does aiming the inputs make up for it?** Not that we could detect. Hardened's inputs are aimed at mistakes, and random's are not, but random
knows the right answer. They let through about as many single real mistakes: 16.9% and 18.6%.

**What it means:** if you have a trusted solution, compare with it. Without one, properties still help: they cut the single real mistakes
that get through from 49.3%, with the examples alone, to 16.9%. But passing them is weaker evidence that a solution is right.

### All comparisons side by side

These comparisons are descriptive, and the rows marked * were added after the scores were seen. A plus means that more mistakes get
through the first grader named, so it does worse:

| Difference in points | B | C, each mistake on its own |
|---|---|---|
| Targeted minus edge, both at 20 inputs | +2.6 (+0.4 to +4.8) | +2.1 (-0.7 to +4.9) |
| Targeted at 50 minus edge at 20 * | -1.5 (-3.1 to +0.1) | -1.7 (-5.0 to +0.8) |
| Hardened minus targeted | +8.5 (+4.9 to +12.7) | +8.4 (+4.1 to +13.7) |
| Hardened minus random * | -5.8 (-12.2 to +1.2) | -1.8 (-8.3 to +5.2) |

When the range includes 0, we can't tell which of the two is better.

### Do graders reject right solutions?

No. No grader rejected any of the 48 right solutions kept aside, or any of the model's 47 right ones, in any draw.

### Other checks

- With only the 156 conventions that the labeller and both reviewers all call one, the answers are the same (hardened on C minus B: -15.4
  points; targeted minus edge: -0.2).
- Nine of the tasks were first tried in a small pilot run. Hardened let through under 0.1% of C as written in the 7 of them that have a
  convention mistake, and 0.9% in the 15 other tasks.
- On set A, hardened still lets through 1.0% at 200 inputs: two bugs of `grade_book` and one of `rota_handover`.

`python -m convgate.tables c` prints the numbers for set C, with every mistake that got through.

## What this doesn't show

- **That hardening improved anything.** (Partly tested since: see the follow-up below.) There is no grader with properties written before seeing set A, so we can't say what seeing
  it added to them. Each grader of a task also has a single author, so differences between graders include differences between authors.
- **One model family wrote everything.** Claude wrote the specs, bugs and graders, and a Claude model wrote set C. Shared blind
  spots would make the graders look better than they are.
- **One older model, picked because it fails.** The first plan was to stop if the newer models made too few mistakes. After round 1 of
  a small pilot run (three tasks; Haiku 5.5 and Sonnet 5.5, 0 of 60 wrong) that was changed to trying an older model instead. Round 2, with harder
  tasks: 1 of 120 wrong, a logic slip. Round 3, Haiku 4.5 on those six tasks: 52 of 60 wrong. Results hold for Haiku 4.5 without
  thinking.
- **Tasks were chosen to provoke mistakes,** so they don't say how often models err in general.
- **"Not detected" isn't "equal".** With 22 tasks, a difference of several points between single real and made-up mistakes could be there.
- **"On its own" is partly made up.** Those copies are the model's code with Claude's repairs.
- **The labels** were made by Claude. The two reviewers agreed with each other on 252 of the 259 bugs they sorted; splitting three
  of them and merging one afterwards gave the 261 here. The rule for sorting was written after the
  first labelling, but before anyone had seen a score on set C. The person answered five questions covering 67 of the 261 bugs, from
  short descriptions and with Claude's proposals in view, and changed one (`labels/checked-by-user.md`).
- **"Wrong" means wrong on 3,000 inputs** (the labels of `room_bookings` use the first 300, as its solutions are slow). The labellers
  named some mistakes that these inputs can't show, all in solutions that count as wrong anyway. They are in no table. Our rules say
  the inputs should have been extended. That was done later, for `room_bookings` on 2026-12-28 and for 14 other tasks on 2026-12-29. No verdict on these solutions changed. A few of the named mistakes still show on no input.
- **Hardening went differently than planned, twice.** The first hardeners also tuned on bugs of their own, so all 24 tasks were
  done again. In the second pass, 15 tasks got one or two rounds more than the stopping rule allows. In all, 8 tasks took one
  round, 11 took two and 5 took three (`docs/hardening/rounds.jsonl`).
- **Some properties add a small case whose answer the spec states.** That is close to a worked example.
- **The split of kinds was random, and some related kinds landed in different sets.** That makes B easier than bugs of a truly
  new sort.
- **Authors were kept apart by instruction, not by locks.** While the edge generators were written, two of the three authors
  saw names of pilot files in a shared folder. By their reports they opened none. The author of one random generator
  (`window_top`) had already read a list of mistakes for that task.
- **The scoring code changed once after B was first scored,** before any score on C: inputs that the spec doesn't allow are drawn again,
  and a hash seed is fixed. A and B were scored again, and the numbers here are the second ones.
- **Sets A and B ran on Python 3.15 on the PC, set C on 3.13 in a container,** because code from a model isn't run on the PC directly.

## Follow-up: did seeing the bugs help?

Added on 2026-12-25 and 26, after the study above, to answer two of its open points. Each test was planned before its scores were seen. The second set
of authors was added after the first set's result.

**Property checks written with and without the bugs.** These are new versions of the hardened grader. For each task, one new author wrote
property checks with set A at hand, and another had the same material but no bugs. After a first set of 48 authors left the answer open, 48 new ones did
the same again, so each task has two authors of each kind. All of a task's checks ran on inputs from the same generator, plus their own changed copies.

| Mistakes that get through at 20 inputs | Written with bugs | Without | Difference in points |
|---|---|---|---|
| The model's mistakes, each on its own (the main result) | 17.7% | 14.7% | +3.0 (-0.1 to +6.4) |
| Set B, made up and kept aside | 15.5% | 13.9% | +1.7 (-1.3 to +4.5) |
| Set A, the bugs that half the authors saw | 13.9% | 11.9% | +2.0 (-0.5 to +4.8) |

By the rule we had fixed in advance, no difference was detected. But at 20 inputs, a benefit of more than a fraction of a point on the model's mistakes is
unlikely, as the range reaches only 0.1 points in favour of seeing the bugs. If anything, the checks written with bugs were slightly worse. Both sets of authors lean
that way, and the range excludes 0 with only 5 inputs (+5.2, +1.9 to +9.1), and also at 20 if we take the checks as they were before the blind review struck
some of them (+3.8, +0.8 to +7.0). These weren't the comparison fixed in advance, and a few tasks carry much of the difference, so that isn't enough to say that seeing
bugs does harm. At 200 inputs the difference is small and unclear (+0.6, -2.2 to +3.4). No grader rejected a right solution. Details: `docs/hardening-test-part-2.md` and `docs/hardening-test-second-set.md`.

**Inputs, with equal numbers of new ones.** When all 20 inputs of targeted are new, it lets through 5.0% of the single mistakes, against 6.3% for edge
(-1.3 points, -4.1 to +0.9): again no difference detected. At 5 inputs targeted did better (12.4% against 19.2%), but its inputs are also
longer, so that can't be put down to seeing the bugs. (The 19.3% for targeted in the earlier table counts changed copies among the 5.) Details: `docs/hardening-test-part-1.md`.

*What it means:* we could not show that studying made-up bugs gave better checks than careful work from the spec and right solutions. The authors without bugs were
asked to work carefully, so this may not hold for checks written in a hurry. And the limits above still hold: one model wrote everything, and the mistakes come from one
older model.

## Earlier work

Whether made-up bugs can stand in for real ones is an old question with mixed answers. [Just et al. (2014)](https://homes.cs.washington.edu/~mernst/pubs/mutation-effectiveness-fse2014-abstract.html)
found that tests which catch more made-up bugs also catch more real ones. [Papadakis et al. (2018)](https://doi.org/10.1145/3180155.3180183)
found that link to be weak once the size of the test suite is taken into account.

Recent papers ask about code written by models:

- [Hamidi et al. (2026)](https://arxiv.org/abs/2609.09315) found that choosing tests by how many made-up bugs they catch gave no clear gain on
  6,066 real faults of five models. Many faults were triggered but not noticed.
- [EvalPlus (2023)](https://arxiv.org/abs/2305.01210) added many tests to a known benchmark, and models' scores fell. When the tests were cut down
  again, those kept for catching real wrong solutions were stricter for GPT-4 than those kept for catching made-up bugs.
- [SWE-ABS](https://arxiv.org/abs/2603.00520) and [Li et al.](https://arxiv.org/abs/2604.01518) (both 2026) strengthened tests with made-up bugs
  and then rejected models' solutions that had passed before.
- [Kim and Tonella (2026)](https://arxiv.org/abs/2612.16085) changed clauses of written specs. On average, tests noticed the change for only 39.4%
  of a task's clauses.

On checking without the right answer, [Liu et al. (2014)](https://doi.org/10.1109/TSE.2013.46) found that a few varied properties of the kind "change the
input, and the output must change like this" did about as well as knowing the answer. Ours did clearly worse, on other programs and mistakes.

We didn't find a study that freezes a hardened grader and compares its misses on made-up bugs and on a model's own mistakes for the same
tasks, that tests a model's mistakes one at a time, or that is about stated conventions in particular. It was a short search, and we read
several of the papers only in part or as abstracts, so such a study may exist. `docs/related-work.md` has the full list and how each was read.

## Run it again

The tables come from saved scores, with no model calls:

    python -m convgate.tables a_hardening_seeds      # set A
    python -m convgate.tables b                      # set B
    python -m convgate.tables c                      # set C
    python -m convgate.tables fresh                  # new inputs among the first 20 and 50
    python -m convgate.equal_inputs table            # follow-up: equal numbers of new inputs
    python -m convgate.two table                     # follow-up: checks written with and without the bugs
    python -m convgate.before_review table           # follow-up: the same before the review struck some checks
    python -m convgate.again table                   # follow-up: the second set of authors, and both sets together

`python -m convgate.score b` (or `c`, `c_own`) scores a set again. The last two need Docker and take hours. The model's replies are in
`tasks/<task>/attempts/c/`.
