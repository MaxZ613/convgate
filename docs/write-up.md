# Do tests hardened on made-up bugs catch a model's real mistakes?

*Draft of 2026-12-25. Labels, specs, made-up bugs and graders were written by Claude.*

## The question

A task states a convention: a window that includes its start but not its end, days in UTC, a payment that takes what is left. A
solution gets it wrong but looks right. Does the grader notice? And if a grader is written with made-up bugs at hand, does it
also catch the mistakes a model really makes?

## In short

1. **Whole solutions: nearly all are caught, but by every grader.** A few examples alone reject 158 of the model's 193 wrong solutions.
   With 20 inputs added, a solution with a convention mistake got past the hardened grader 0.6% of the time, and past plain random
   inputs 1.1%. The made-up bugs of the same tasks got past hardened 15.7% of the time.
2. **A likely reason is that mistakes come in bundles.** The wrong solutions have 3.4 mistakes each on average, crashes and logic slips
   included, and one is enough to be caught. With all others repaired, a real convention mistake got past hardened 16.9% of the
   time. That is no detected difference from made-up bugs, but one of several points either way is possible.
3. **Having seen made-up bugs gave no detected gain** over inputs aimed at the spec's edges. This isn't a clean test: about 15 of the
   20 inputs of that grader are changed copies of the other 5, which the properties need.
4. **Judging without a reference has a price.** On the same inputs, properties let through 16.9% of single mistakes, against 8.5% with a
   reference (8.4 points more, 4.1 to 13.7). Even with inputs aimed at mistakes, properties did not detectably beat plain random
   inputs judged by a reference.

## What we did

- **24 tasks.** Each has a spec that states every rule, one Python function to write, four right solutions written
  differently, and a truth check: 3,000 inputs and two independent references. No grader sees these inputs.
- **Three sets of wrong solutions.** For each task we listed the kinds of mistake one could make and drew at random which
  kinds go to set A and which to set B: 164 made-up bugs each. Set C is what `claude-haiku-4-5-20251001` wrote when given only
  the spec, 10 attempts per task. All 240 replies held usable code.
- **Five graders per task.** All start with a few examples, judged by a reference answer. All but the first add 5, 20, 50 or 200
  generated inputs.

| Grader | Added inputs | Judged by | Whoever wrote it saw |
|---|---|---|---|
| Naive | none | reference | the spec |
| Random | plain random | reference | the spec |
| Edge | aimed at the spec's edges | reference | the spec |
| Targeted | aimed at mistakes | reference | the spec, set A, two right solutions, and the reference |
| Hardened | the same as targeted | properties | the same; properties may not use the reference |

- **A property** may state facts about the output, totals that must be conserved, or how the output must change when the
  input is changed in a known way. It may not work out the answer. A fresh reviewer read 560 of them and struck 12.
- **A changed input counts as an input,** for targeted too. So of their first 20 inputs, 4.9 are new on average and the rest are
  changed copies. Random and edge get 20 new ones.
- **Labels.** Claude found each mistake in set C and proved it with a repair. It is a *convention* mistake if the wrong behaviour can be told
  as another rule for something the spec states, *logic* if not, and a *crash* if the code stops, hangs or gives the wrong type of
  answer. Two fresh Claude reviewers sorted the bugs again, and a person checked a sample.
- **Order.** Graders were frozen before any of them met set B, set C or the right solutions kept aside. Set C was scored before the
  labels were settled, but into files that nobody opened until the person had checked them (`docs/sealed.md`).
- **Measure.** A bug's escape rate is the share of 40 random seeds on which a solution with it passes, averaged over a task's bugs
  and then over tasks. Intervals resample whole tasks.

## Results

How often a solution passes at 20 inputs. The last two columns are for convention mistakes.

| Grader | A, made up, seen | B, made up, kept aside | C, the model's solutions as written | C, each mistake on its own |
|---|---|---|---|---|
| Naive (examples only) | 57.5% | 52.1% (45.6 to 58.8) | 12.2% (4.8 to 21.3) | 49.3% (38.1 to 60.4) |
| Random | 24.0% | 21.0% (15.5 to 27.1) | 1.1% (under 0.1 to 2.3) | 18.6% (11.5 to 26.7) |
| Edge | 3.0% | 4.2% (2.5 to 6.1) | 0.3% (0.0 to 0.8) | 6.3% (3.3 to 10.1) |
| Targeted | 1.2% | 6.8% (4.1 to 9.9) | 0.1% (0.0 to 0.3) | 8.5% (5.0 to 12.5) |
| Hardened | 3.8% | 15.2% (10.6 to 20.2) | 0.6% (under 0.1 to 1.6) | 16.9% (10.2 to 24.2) |

A and B cover 24 tasks and 164 bugs each; the examples alone reject 69 and 78 of them. A's numbers are no finding, as targeted and
hardened were tuned on it, on these same seeds. C covers the 22 tasks with a convention mistake, and 192 different ones. "On its own"
means the model's solution with all its other mistakes repaired.

**Set C.** 193 of 240 solutions are wrong, with 665 mistakes. Those are 261 different bugs: 192 break a stated convention, 32 are
slips in logic, and 37 are crashes or answers of the wrong type.

**Main question, fixed in advance: hardened on C against B.** On the 22 tasks that have both, 15.1 points fewer get through on C (10.1
to 20.6). With each mistake on its own, a comparison that is only descriptive, it is 1.1 points more (4.2 fewer to 6.9 more), higher in
7 tasks and lower in 14.

**Main comparison, fixed in advance: targeted against edge on C.** 0.2 points fewer get through targeted (0.5 fewer to 0.0), so no
difference was detected. With so few escapes there was little room for one.

**Other comparisons, all descriptive.** The two rows marked * were added after the scores were seen.

| Points more that get through | B | C, each mistake on its own |
|---|---|---|
| Targeted instead of edge, both at 20 inputs | 2.6 (0.4 to 4.8) | 2.1 (-0.7 to 4.9) |
| Targeted at 50 (about 12 new) instead of edge at 20 * | -1.5 (-3.1 to 0.1) | -1.7 (-5.0 to 0.8) |
| Hardened instead of targeted | 8.5 (4.9 to 12.7) | 8.4 (4.1 to 13.7) |
| Hardened instead of random * | -5.8 (-12.2 to 1.2) | -1.8 (-8.3 to 5.2) |

So whether edge or targeted looks better depends on how inputs are counted. The second row isn't clean either, as targeted has more
inputs in all there.

**Solutions by number of mistakes** (also added after the scores were seen; averages over solutions).

| Mistakes in the solution | Solutions | Pass the examples | Pass hardened at 20 inputs, on average | Pass it on at least one seed |
|---|---|---|---|---|
| 1 | 27 | 13 | 6.6% | 3 |
| 2 | 43 | 13 | 0.9% | 3 |
| 3 or more | 123 | 9 | 0.0% | 0 |

A model that makes fewer mistakes per solution might lose some of this protection. We didn't test another model, and these groups also
differ in their tasks.

**Right solutions.** No grader rejected any of the 48 kept aside, or any of the model's 47 right ones, on any seed.

**Other cuts.**

- With only the 156 conventions that the labeller and both reviewers all call one, the answers are the same (hardened on C minus B: -15.4
  points; targeted minus edge: -0.2).
- Hardened let through under 0.1% in the 7 pilot tasks that have a convention mistake (of 9), and 0.9% in the 15 other tasks.
- 12 of the 192, each on its own, pass hardened at 200 inputs on every seed. Examples: a night extra dropped on holidays, a book still out
  that is never overdue, a monthly series that ends at the first month without its day.
- On set A, hardened still lets through 1.0% at 200 inputs: two bugs of `grade_book` and one of `rota_handover`.

`python -m convgate.tables c` prints all of it, with every mistake that got through.

## What this doesn't show

- **That hardening improved anything.** There is no grader with properties written before seeing set A, so we can't say what seeing
  it added to them. Each grader of a task also has a single author, so differences between graders include differences between authors.
- **One model family wrote everything.** Claude wrote the specs, bugs and graders, and a Claude model wrote set C. Shared blind
  spots would make the graders look better than they are.
- **One older model, picked because it fails.** The first plan was to stop if the newer models made too few mistakes. After round 1 of the
  pilot (Haiku 5.5 and Sonnet 5.5, 0 of 60 wrong) that was changed to trying an older model instead. Round 2, with harder
  tasks: 1 of 120 wrong, a logic slip. Round 3, Haiku 4.5 on those six tasks: 52 of 60 wrong. Results hold for Haiku 4.5 without
  thinking.
- **Tasks were chosen to provoke mistakes,** so they don't say how often models err in general.
- **"Not detected" isn't "equal".** With 22 tasks, a difference of several points between single real and made-up mistakes could be there.
- **"On its own" is partly made up.** Those copies are the model's code with Claude's repairs.
- **The labels** were made by Claude. The two reviewers agreed with each other on 252 of 259 bugs. The rule for sorting was written after the
  first labelling, but before anyone had seen a score on set C. The person answered five questions covering 67 of the 261 bugs, from
  short descriptions and with Claude's proposals in view, and changed one (`labels/checked-by-user.md`).
- **"Wrong" means wrong on 3,000 inputs** (the labels of `room_bookings` use the first 300, as its solutions are slow). The labellers
  named some mistakes that these inputs can't show, all in solutions that count as wrong anyway. They are in no table. Our rules say
  the inputs should have been extended, and that wasn't done.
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

## Earlier work

`docs/related-work.md` has the list; many of the papers were read only as abstracts. Whether made-up bugs stand in for real ones is an
old question with mixed answers, and recent papers ask it for code written by models. We didn't find one that freezes a hardened grader
and then compares its misses on made-up bugs and on a model's own mistakes for the same tasks, or one about stated conventions in
particular.

## Run it again

The tables come from saved scores, with no model calls:

    python -m convgate.tables a_hardening_seeds      # set A
    python -m convgate.tables b                      # set B
    python -m convgate.tables c                      # set C
    python -m convgate.tables fresh                  # new inputs among the first 20 and 50

`python -m convgate.score b` (or `c`, `c_own`) scores a set again. The last two need Docker and take hours. The model's replies are in
`tasks/<task>/attempts/c/`.
