# Plan: do newer models leave fewer mistakes in each wrong solution?

*2026-12-27. The user approved the counting. Fixed before any of the new solutions is labelled. No calls to a paid API; no grader is run or changed.*

[stronger-models.md](stronger-models.md) found that the hardened grader passes more of Haiku 5.5's and Sonnet 5's wrong solutions than of Haiku 4.5's.
A possible reason is that they hold fewer mistakes, so that fewer things give them away. This is the "second result" of
[stronger-models-plan.md](stronger-models-plan.md).

## What is counted

- All 114 wrong solutions of the two newer models, in 19 tasks.
- Mixed in: 2 of Haiku 4.5's wrong solutions per task, drawn at random (1 in `daily_z`, which has no more): 37. Their first count stays hidden.
- Labellers see neutral numbers in a random order, not which model wrote what. They don't see graders, scores or earlier labels. The key is in
  `docs/counting/key.json`, outside their folders.
- The instructions are those of the first study (`docs/briefs/s6-count.md` follows `s5-label.md`), and one labeller does a whole task. Each mistake is proved by a repair.
- A blind reviewer then checks whether mistakes were split or merged by one rule, again without knowing the models.

A solution's count is its number of labelled mistakes of any kind, each shown by its repair. One that can't be repaired in full counts with what is shown,
and is listed.

## What is reported

1. **Main result, per model:** mistakes per wrong solution, minus Haiku 4.5's, averaged over a task's solutions, then over the tasks both have. "Detected" if the 95%
   interval from resampling tasks excludes 0. Haiku 4.5's counts are the first study's, for all its wrong solutions.
2. **Do the two rounds count alike?** The 37 mixed-in solutions, new count minus first count, averaged the same way. If its interval excludes 0,
   or the average is more than half a mistake off, the main result is only called detected if it also holds after taking that average off.
3. **Is the number of mistakes enough to explain it?** Descriptive: the share passing the hardened grader at 20 inputs, by number of mistakes (1, 2, 3 or more), for
   the newer models and Haiku 4.5.
4. As the main result of the comparison leaned on `shift_pay` and `room_bookings`: number 1 without these two, and leaving out each task in turn.

We publish whichever way it comes out.

## Limits known in advance

- Repeated attempts often share one mistake, and only 14 and 15 tasks can be compared.
- A link between fewer mistakes and slipping through is not proof that the one causes the other.
- Mistakes that the truth inputs can't show aren't counted, for any model.
- A labeller may guess from its style that a solution is by an older model.

## Changes

- 2026-12-27, with four of the five folders labelled and before any count was matched to a model: the script is written (`convgate/counting.py`). The main result
  uses the counts after the blind reviewer's corrections (`docs/counting/corrections.json`); the counts before them are printed beside it.
- 2026-12-27, after the counts were known: more checks, most of them the reviewer's idea ("Afterthoughts" in the script). They change no rule.
- 2026-12-27: all four labellers so far said that style lets them guess which solutions share a model. None was told, and none could check a guess.
