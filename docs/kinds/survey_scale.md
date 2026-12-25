# Kinds of mistake: `survey_scale`

From `tasks/survey_scale/spec.md` alone. The order means nothing.

| Kind | Rule it breaks | The mistake |
|---|---|---|
| reversing formula | `lowest + highest - answer` | The item is turned with another sum, such as `highest + 1` or `highest`, which is right only for some ranges. |
| codes as answers | Answers outside the range are missing | A number outside the range is scored or counted as a valid answer. |
| which sheet | The sheet with the most valid answers is used | The first or the last sheet of a person is used, however full it is. |
| equally full sheets | The last of them is used | The first of the equally full sheets is used. |
| limit on missing | At most `max_missing` are missing | Exactly `max_missing` missing answers already cost the person the score. |
| reach of the limit | Missing answers are counted per scale | Missing answers of the whole sheet are held against each scale. |
| replacing | A missing answer becomes the person's mean on that scale | It is left out of the sum, or replaced by another number. |
| rounding | An exact half is rounded up | A half goes to the even number, or the score is cut off. |
| score on a cut | Only cuts below the score count | A score equal to a cut is put in the band above it. |
| flat as given | Flat is judged before reversing | The item scores after reversing are compared, not the answers as given. |
| flat with gaps | At least `flat_from` valid answers, all the same | Missing answers stop a sheet from being flat, or `flat_from` itself is not enough. |
| flat in the statistics | Flat sheets are scored but left out of the statistics | They count in `n`, mean and variance, or lose their scores. |
| basis of the statistics | Mean and variance use the exact scores | The rounded scores are used. |
| divisor | The variance divides by `n - 1` | It divides by `n`. |
