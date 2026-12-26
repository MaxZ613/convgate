# survey_scale: report

Rounds used: 1 of 3. The rereading after it found nothing to change. Both right solutions pass both graders on all 40 seeds
at 5, 20, 50 and 200 inputs. The folder has no wrong solutions, so how much the files catch is not measured here.
A script of mine also tried both right solutions on 4,500 inputs and their changes (1,500 targeted, 500 plain random, 2,500 at
the limits of the spec): every changed input was allowed, `data` stayed as it was, and no property rejected an answer.

## Properties

`check`, on one output:
- Kind 1: shape, keys, integer types; fractions in lowest terms with a positive denominator; scales in order of first
  appearance; one entry per person, in an order in which their sheets stand.
- Kind 1: mean and variance are null exactly when `n` says so; variance not negative.
- Kind 1, bounds: score, band, `n` at most the non-flat people with a score; a flat person has a sheet with at least
  `flat_from` valid answers. A scale where nothing is missing has a score.
- Kind 1, order: the same score has the same band, a higher score no lower one.
- Kind 2: `n` times the mean is the sum of the shown scores, within rounding.

`changes` and `compare`, all kind 3 (up to 4 changes per input, so 5 inputs are one input and its changes):
- Twin and cuts: missing answers written differently, range widened at both ends alike, unused sheets added, cuts added,
  one person copied. Nothing changes except that bands grow by the added cuts below the score, the twin gets the same entry,
  and `n`, total and squares grow by one exact score that rounds to the one shown.
- Nobody flat: items turned round with their answers, a new scale with a differing answer, a new scale nobody answered.
  Scores and bands stay, nobody is flat, those who were flat join the statistics, the empty scale has no scores.
- Scales turned round: `reversed` flipped for whole scales. Scores and mean are mirrored; flat, `n` and variance stay.
- Scales enlarged: every item twice plus one unanswered item per scale, limits moved to match. Exact scores grow by the
  ratio of the sizes, the variance by its square; flat and who has a score stay.

## For the reviewer: closest to the line

- "A flat person has a sheet with at least `flat_from` valid answers" is one direction of the flat rule only.
- "Nobody flat" gives a known answer for `flat`, but as the effect of the added answer.
- With `n` = 1 the total in kind 2 is one exact score, so it ties the mean to the score shown. It pins neither.

## What no allowed property here catches

- A limit on missing answers that is too generous by one (`max_missing + 1`): enlarging keeps it consistent. Only the
  targeted inputs aim at it.
- `n` smaller than it should be is not compared with the people directly, since that would pin `n`. The changes that add
  people to the statistics cover it only in part.
- Missing answers counted towards `flat_from`: caught only if none of the person's sheets has enough valid answers.
- Rounding a half to even: caught when a mirrored total is odd, or through the twin or a scale with few people.

## Deviations

- None from the brief. `check.py` was not opened. No wrong solutions were written or run.
- Throwaway scripts are in `scratch/`.
- Nothing outside this folder was opened, listed or searched. The project's `CLAUDE.md` was in my context from the start;
  it describes the experiment in general and says nothing about wrong solutions of this task.
