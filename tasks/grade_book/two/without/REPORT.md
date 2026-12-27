# grade_book

Rounds used: 1 of 3. Both right solutions pass on 40 of 40 seeds at 5, 20, 50 and 200 inputs, on my inputs and on the plain
random ones. A reread of the spec before the round found nothing more to change; the files have not changed since.

Extra check (`scratch/stats.py`): one right solution on 40 other seeds of my inputs (8000 inputs) and 60 seeds of odd allowed inputs
(12000, among them the ends of the date range, 40 assignments, 30 students): no input that isn't allowed, no false rejection.

## Properties

`check` (all kind 1): keys, types, order of students and categories; result and total null or 0 to 1000; grade listed; total,
grade and results are null together; total between the lowest and highest result; the grade's `from` not above the total
(one bound); `dropped` has at most `drop` ids, only regular marks that count for the student, in order, no repeats, at least one kept;
no result without a regular mark.

Changes (each input gets "same" and up to three of the others, those that fit it):

- `same` (kinds 2 and 3): a random mix of steps without effect on totals, grades and results.
  - Kind 2: points moved between on-time marks where nothing is dropped.
  - Kind 3, items added: a lowest mark together with `drop` + 1 (it must be dropped, the others as before); a category without a
    result; excused or not yet due work; bonus work of 0 points, or of more where the result is full or absent; 0 points for
    missing work.
  - Kind 3, scales, shifts and orders: weights; `max` with points; days against `late_percent`; all dates; marks, students,
    categories and assignments; early to on time; later due dates; more days once half is lost; other contents of excused entries.
- `mirror` (kinds 2 and 3): points become `max` minus points, limits and minimums 100 minus themselves. Results and totals add up to
  1000 or 1001 (halves up), and the two grade positions add up to a known sum.
- `late` (kind 3): all marks of a category some days later (result falls by days x percent, total by the weight's share), or so late
  that half is lost (result halved). Same marks dropped, grade not better.
- `minimums` (kind 3): other minimums. Total and results stay, the grade moves by the difference in steps.
- `split` (kinds 2 and 3): a category becomes two with weights like their sums of `max`. The total stays, exactly.

## Not caught, or only weakly

- The full weighted total from the results, and the full list of dropped marks, are not checked directly: that would be working
  them out. They are only tested through changes.
- Mirror works only for students without late work, drops or bonus points. So a wrong comparison with a limit or a minimum that
  shows only together with those is caught only by chance.
- When one of the two grades is the last one, the grade relations are only bounds.
- A rounded total equal to a limit is ambiguous for students with several results, so there either grade passes.

## Points for the reviewer

- "total, grade and results are null together" is counted as a fact inside the output (kind 1).
- `mirror` and `minimums` use a divisibility test on the student's points to tell whether a result is exactly a whole percent (or a
  half tenth). It decides which relation between two outputs applies; no output is compared with a computed value.

## Deviations

None from the brief. No wrong solutions were written or run. The task has no `wrong/` folder here, so the round only ran the right
solutions. I opened nothing outside this folder; throwaway scripts are in `scratch/`.
