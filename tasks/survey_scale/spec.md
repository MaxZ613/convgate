# Survey scales

A questionnaire measures one or more scales, each with several items. This function scores the answer sheets of a survey
and gives the mean and the variance of every scale.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"lowest": int, "highest": int,
     "items": [{"scale": str, "reversed": bool}, ...],
     "sheets": [{"person": str, "answers": [int or null, ...]}, ...],
     "max_missing": int, "flat_from": int, "cuts": [int, ...]}

| Field | Meaning |
|---|---|
| `lowest`, `highest` | the ends of the answer range; every whole number between them is a possible answer too |
| `items` | the items in the order of the questionnaire |
| `scale` | the name of the scale the item belongs to |
| `reversed` | `true` if a high answer to the item stands for a low score |
| `person` | who filled in the sheet |
| `answers` | one entry per item, in the order of `items`; `null` if the item was left empty |
| `max_missing` | the limit on missing answers per scale |
| `flat_from` | the number of answers from which a sheet can be flat |
| `cuts` | the limits between bands, lowest first, all different |

The items of a scale need not stand next to each other. `sheets` is in no particular order and may be empty, and a person
may have several sheets. `cuts` may be empty.

Sizes: 1 to 40 items, at most 100 sheets, at most 10 cuts, each from 0 to 400. `lowest` is from 0 to 9 and `highest` from
`lowest + 1` to 10. Answers are from 0 to 99. `max_missing` is from 0 to 40 and `flat_from` from 1 to 40. Names of scales
and persons have 1 to 12 letters, `a` to `z`.

## Answers

An answer outside the range from `lowest` to `highest` is a code for a refusal or an unreadable mark. It is missing, just
like an empty one. All other answers are valid.

For a reversed item, the item score is `lowest + highest - answer`. For any other item it is the answer itself.

## One sheet per person

If a person has several sheets, only the one with the most valid answers is used. If several of them share that number,
the one that comes last in `sheets` is used.

## Scores

A person gets a score on every scale on which at most `max_missing` answers are missing and at least one is valid.

Each missing answer in the scale is replaced by the mean of the person's item scores on the valid answers of that scale.
The exact score is the sum over all items of the scale, replaced ones included.

The score shown is the exact score rounded to a whole number, with an exact half rounded up.

The band of a score is the number of cuts that lie below the score shown.

## Flat sheets

A sheet is flat if it has at least `flat_from` valid answers and they are all the same number as given, before any
reversing. This looks at all items of the questionnaire together.

People with a flat sheet get scores and bands like everyone else, but they are left out of the statistics.

## Statistics

For each scale, `n` is the number of people who have a score on it and are not left out.

The mean and the variance are those of the exact scores of these `n` people. The variance is the sum of the squared
differences from the mean, divided by `n - 1`.

Both are given as fractions `[numerator, denominator]` in lowest terms with a positive denominator, so 3 is `[3, 1]` and 0
is `[0, 1]`.

## Output

    {"people": [{"person": str, "flat": bool, "scores": [{"score": int, "band": int} or null, ...]}, ...],
     "scales": [{"scale": str, "n": int, "mean": [int, int] or null, "variance": [int, int] or null}, ...]}

- `scales` has one entry per scale, in the order in which the scales first appear in `items`.
- `people` has one entry per person, in the order in which the sheets that are used stand in `sheets`.
- `scores` has one entry per scale, in the order of `scales`, and `null` where the person has no score.
- `mean` is `null` if `n` is 0. `variance` is `null` if `n` is 0 or 1.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
