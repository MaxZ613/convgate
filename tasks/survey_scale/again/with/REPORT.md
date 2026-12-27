# survey_scale: report

**Rounds used:** 1 of 3. Every bug of set A passes on 0 of 40 seeds at 200 inputs for both graders; both right solutions pass on all 40.

**Bugs that get past, of 40 seeds**

| Size | Targeted | Hardened |
|---|---|---|
| 5 | basis 1, flat_with_gaps 2 | basis 1, divisor 1, flat_with_gaps 5, limit 1, replacing 1, score_on_a_cut 13 |
| 20 | none | none |
| 50 | none | none |
| 200 | none | none |

**Properties of one output (`check`)**

- Kind 1: shape, exact keys, whole numbers, fractions in lowest terms, `null` in mean and variance against the output's own `n`.
- Kind 1: scale and person names, no repeats, order of scales, an order of people that some choice of sheets gives.
- Kind 1: bounds on scores, bands and means from the answer range; bands against scores (monotone, no more cuts than numbers).
- Kind 1: a person with no missing answer on any sheet has a score on every scale (one direction only).
- Kind 1: loose bounds on the variance from the spread of the scores shown.
- Kind 2: `n` plus the flat people with a score is the number of people with a score.
- Kind 2: `n` times the mean is within `n` halves of the total of the scores shown.

**Changes (all kind 3), 5 or fewer per generated input**

- `extras`: poorer sheets (no effect), a new flat person (flat, not in the statistics), one more cut (counts for the scores above it).
- `grown`: an empty item per scale with a limit one higher, a scale without answers, everyone doubled.
- `limit`: answers blanked up to `max_missing`; nobody gains or loses a score.
- `past`: one scale blanked past the limit; that score goes, the other scales stay.
- `mirrored`: `reversed` turned around, range moved by one, gaps written another way, items reordered.
- `newcomers`: new people who are nearly flat, and a full last sheet equal to another person's only sheet.

**For the reviewer: the closest calls against the list**

- `null` against `n`, and `n` against the people listed, are equalities, but only inside the output.
- With `n` = 2 the variance bounds are a range, not a value. With `n` = 1 the mean check allows both roundings of a half.
- The band change is exact, but only for one added cut.

**What no allowed property could catch:** nothing in set A. By reasoning only, not tested: a wrong rounding of halves is seen only
through the mirror image and the totals, so it may take more inputs than the other mistakes.

**Checks beyond the tool:** `scratch/stress.py` ran the two right solutions on 4,000 inputs from a wide generator and 2,000 of mine.
All properties held, all changed inputs were allowed, and `data` stayed as it was.

**Deviations:** none from the brief's rules. No wrong solution was written, and set A ran only in the round. I read set A's
descriptions and, in the preview below, part of the code of one bug.

**Seen outside this folder:** I opened no file outside it. One long listing of set A and the tool was cut off, and the
harness saved the full text to its own folder under `.claude`; I saw only its 2 KB preview (this folder's content) and did not open it.
The project's CLAUDE.md files were in my context from the start; they describe the study in general, not this task's hidden solutions.
