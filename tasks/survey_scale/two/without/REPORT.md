# survey_scale

**Rounds used: 1 of 3.** After it, a rereading of the spec found nothing to change. Both right solutions pass both graders on
40 of 40 seeds at 5, 20, 50 and 200 inputs, and pass the properties on the plain random inputs.

Each generated input has up to 4 changed ones, so 5 inputs are usually one generated input with all four changes.

## Properties of one output (`check`)

- Kind 1: exact keys and types; one entry per scale in order of first appearance; one entry per person in an order that some choice
  of sheets gives; scores and means within the range of the scale; null mean at n = 0 and null variance at n < 2; lowest terms,
  positive denominators; denominators that a number of valid answers can give; variance not negative and at most what the range allows.
- Kind 1: a flat person has at least `flat_from` valid answers (a bound, one direction only).
- Kind 1: a band depends on the score shown, never falls as it rises, and rises by at most the difference of the scores.
- Kind 2: the people with a score who are not flat add up to `n`.
- Kind 2: the scores shown add up to `n` times the mean, but for rounding (more than -1/2, at most +1/2 per person).

## Changes and what they must do (all kind 3)

- `additions`: sheets that are not used, other marks for missing, `max_missing` and `flat_from` moved where no sheet comes to lie on the
  other side, items in another order: no effect. Added cuts: each raises the bands of the scores above it by one. An added flat
  person is flat, not in the statistics, and has a score where nothing is missing; an added empty sheet is not flat and has no score.
- `shift and copies`: range and answers move by d, so scores and means move by d times the number of items. Everybody is there twice:
  `n` and the sum of squared differences double.
- `turned items`: where all items of a scale change direction, scores and means mirror and the variance stays. Other scales
  swap items and directions: who is flat, and the order of people, stay.
- `empty items`: c unanswered items more per scale and `max_missing` up by c: scores and means grow as the number of items, the variance
  by its square. More than `max_missing` on one scale, or a new scale nobody answered: no scores there.

## For the reviewer: the closest to the line

- `n` equals a count made from the output's own `people`. I read it as a total conserved inside the output (kind 2).
- The sum of scores against `n` times the mean leaves one possible score at `n` = 1, given the output's own mean.
- `changes` counts valid answers per sheet, to know which added sheets are unused and how far a limit can move.
- The fuzz script in `scratch/` used `check.py`'s reference answer as a right output. The two files don't import or copy it.

## What no allowed property could catch

- Nothing certain, but some catches need luck, because the exact scores are not in the output:
  - A mistake that only shows on one boundary (`<` for `<=` at `max_missing`) needs a limit that can move past nobody. That holds in about
    57% of the `additions` inputs, so 5 inputs may miss it.
  - An exact half rounded the wrong way shows only if such a half occurs and the shift is odd, or in some mirrored scores.
  - A cut equal to a score needs an added cut that lands on a shown score (about 78% of the `additions` inputs).
- Mistakes that treat the original and the changed input alike, and stay inside all bounds, would pass. I know of none for sure.

## Deviations and outside view

No wrong solutions were written or run. Extra check: 2,500 extreme inputs with their changes, all allowed and accepted.
I opened, listed and searched nothing outside this folder. The session itself showed me the project's and the user's `CLAUDE.md`
without my asking: general rules, run commands and the experiment's rules, no wrong solutions and no truth inputs.
