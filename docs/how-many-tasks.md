# How many new tasks would settle the newer-models question?

2026-12-27. A planning estimate, simulated by `python -m convgate.how_many` from the results in [stronger-models.md](stronger-models.md). It uses no new data
and no model calls. Nothing here is approved to be built. *Run again on 2026-12-28, after two solutions were relabelled; one number moved, by one point.
The truth inputs added on 2026-12-29 changed none of the results it uses.*

**The question.** Newer models' wrong solutions passed the hardened grader more often than Haiku 4.5's (+16.6 and +12.0 points), but two tasks carry most of
that. How many new tasks would show, on their own, whether it is real?

**The method.** Each simulated new task gets a difference drawn from the ones seen. The big unknown is how common tasks like the two largest are, so there are
three guesses. "Settled" is stricter than the first rule: the interval must exclude 0 *and* the sign flip must give p < 0.05.

| Tasks like the two largest turn up | Chance with 30 comparable tasks | 40 | 60 | 80 |
|---|---|---|---|---|
| as often as seen | 91% to 92% | 97% to 99% | 100% | 100% |
| half as often | 76% to 79% | 89% to 92% | 98% to 99% | 100% |
| never | 46% to 51% | 65% to 66% | 82% to 89% | 93% to 96% |

The two numbers are for Sonnet 5 and Haiku 5.5. Without a real difference, both rules together say yes in 2% to 3% of runs.

**Comparable is not the same as written.** Only 14 and 15 of the 24 tasks could be compared, because both models must get a task wrong. At that rate, 40 comparable
tasks take 64 to 69 written ones. Harder tasks would waste fewer.

**Weak points.** The guesses rest on 14 and 15 differences, so the real chances could be well off. The script also prints old and new tasks together. Those chances look high because the old
result, which made us ask, is counted again; the new tasks alone are the fair test.
