# The user's check of the labels, 2026-12-25

Done in chat, with all scores of set C still sealed. The user answered questions that Claude had written from
`docs/labelling/sample.md` (67 of 261 bugs). They were shown short descriptions, not the solutions' code. Claude gave its own
recommendation with each question, so this is agreement after seeing a proposal, not a blind sorting.

| Question | Entries | Answer |
|---|---|---|
| Does a slip count as a convention mistake if its result amounts to another rule? | part C, about 33 | yes |
| Does inexact decimal arithmetic count as one where the spec needs an exact result? | 52, 59 | yes |
| Are errors, endless loops and the wrong sort of answer crashes? | 40, 42, 45, 46, 60 | yes |
| Are the seven on which the reviewers differ logic slips? | 21 to 27 | yes, except 24 |
| Do 20 drawn at random from those with full agreement look right? | 1 to 20 | yes |

**Changed:** 24, rating_update `first_absence_counted_from_second_period`, from logic to convention. The user asked for more detail and
then decided: it can be told as the rule "the first period doesn't count as an absence", as with entry 41.
