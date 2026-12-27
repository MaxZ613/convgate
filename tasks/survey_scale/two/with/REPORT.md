# survey_scale: report

Rounds used: 1 of 3. The tool counts it as done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both
right solutions pass on 40 of 40. Nothing was changed after the round.

## Bugs that still get past (seeds of 40)

| Bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| flat_with_gaps | 0 | 0 | 25 | 0 |
| the other six | 0 | 0 | 0 | 0 |

At 50 inputs, flat_with_gaps passes the hardened grader on 6 of 40. At 5 inputs, from 0 to 5 seeds pass the targeted grader, and
from 0 to 37 the hardened one (flat_with_gaps 37, limit_on_missing 14, divisor 12, the others 0 to 5).

## Properties

`check`
- Kind 1: keys, types, fractions in lowest terms; scales and people complete, once each; scale order; people order where it follows
  from the places of the sheets; scores, means and bands within bounds; equal scores have equal bands, higher ones no lower band;
  null mean or variance only at the n the spec names; variance not negative.
- Kind 2: n is the number of unflat people with a score; n times the mean is within n/2 of the total of the shown scores (n > 1).

`changes` and `compare`, all kind 3
- added: sheets with fewer valid answers, or as many but earlier; a person without a valid answer; a person with a flat sheet; new
  cuts. Only the bands above a new cut rise, by one each, and the statistics stay.
- unanswered: j empty items in every scale and the limit j higher. Exact scores grow by (size + j) / size.
- turned: `reversed` flipped for some scales. Score and old score add up to size * (lowest + highest), one more for a half.
- repeated: the questionnaire k times, limits to match, everybody twice under a new name. Mean times k, n doubled, squares doubled.
- moved: answers and range shifted, range widened. Scores move by a known number; in scales with both kinds of items only bounds.

Closest to the line, for the reviewer: the rise of a band by new cuts (the spec states that whole effect), and n as a count of the
output's own people. The total of the shown scores against the mean leaves out n = 1, where it would pin the mean's rounding.

## What no allowed property could catch

Nothing in set A. Weak spots:
- flat_with_gaps: a flat sheet with a gap that is wrongly called not flat stays so under most changes. It shows only when a sheet
  without gaps is flat and "unanswered" adds gaps to it. Inputs with more such sheets would have caught it sooner, but the tool allows
  no round after one that caught everything at 200, so this stays as it is.
- An error that has the same effect before and after every change, and breaks no bound, would pass.

## Deviations

- One throwaway script, `scratch/stats.py`, counts what the generated inputs contain. It runs the right solution `running_sums`
  directly, outside the tool. No wrong solution was written, and set A ran only in the round.

## Anything seen from outside this folder

I opened nothing outside. The session itself showed me the project's CLAUDE.md (how the study is set up: sets B and C exist, who may see
what), without any content of those sets. One long command output was saved by the session outside the folder; I did not open it.
