# Grade book

A course has assignments in several categories. The function works out each student's result per category, the total and
the grade, as they stand on a given day.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"as_of": "YYYY-MM-DD", "late_percent": int,
     "categories": [{"name": str, "weight": int, "drop": int, "minimum": int}, ...],
     "assignments": [{"id": str, "category": str, "max": int, "due": "YYYY-MM-DD", "bonus": bool}, ...],
     "grades": [{"grade": str, "from": int}, ...],
     "students": [str, ...],
     "marks": [{"student": str, "assignment": str, "points": int, "submitted": "YYYY-MM-DD", "excused": bool}, ...]}

| Field | Meaning |
|---|---|
| `as_of` | the day for which the results are worked out |
| `late_percent` | the deduction per day for late work |
| `weight` | the weight of the category in the total; the weights need not add up to 100 |
| `drop` | how many marks are dropped in the category |
| `minimum` | the result, in percent, that is expected in the category |
| `max` | the points an assignment is marked out of |
| `bonus` | `true` for a bonus assignment, `false` for a regular one |
| `from` | the lowest total, in percent, for the grade |
| `points` | the points given for the work, from 0 to `max` |
| `excused` | `true` if the student is excused from the assignment |

`grades` runs from the best grade to the worst, each with a lower `from` than the one before it, and the last `from` is 0.
`marks` is in no particular order and may be empty. It has at most one entry per student and assignment, and every entry has
`points` and `submitted`, whether or not `excused` is `true`. No mark was submitted after `as_of`, but assignments may be due
after it. `assignments` may be empty, and a category may have no assignments. Every category, student and assignment named in
`assignments` or `marks` is one of those listed.

Sizes: 1 to 30 students, 1 to 6 categories, at most 40 assignments and 1 to 10 grades. `weight` and `max` are from 1 to 100,
`drop` from 0 to 10, `late_percent`, `minimum` and `from` from 0 to 100. Student names, category names, assignment ids and
grades are all different within their list and have 1 to 12 characters, all of them letters or digits. All dates are real
calendar dates in the years 2000 to 2099.

All results are worked out exactly. Rounding happens only where the output is described.

## Marks

An assignment from which the student is excused is left out for that student, whatever else its entry says.

If a student has no entry for an assignment, the work is missing. Missing work counts as a mark of 0 points if the assignment
was due before `as_of`. If it is due on `as_of` or later, it is left out for that student.

Work submitted after its due date is late. For each day it is late, `late_percent` percent of the assignment's `max` is
deducted from its points. The deduction is never more than half of the points given for the work.

From here on, the points of a mark are the points after this deduction.

## Dropped marks

In each category, the student's `drop` lowest marks of regular assignments are dropped. Marks are compared by their points as
a share of the assignment's `max`. Between marks with equal shares, the one with the higher `max` is dropped first, and if
those are equal too, the one whose assignment comes first in `assignments`.

At least one regular mark is kept: if a student has `drop` regular marks in the category or fewer, all but one are dropped.
Bonus marks are never dropped and don't count here.

## Category results

The result of a category is the sum of the points of all marks that are left, bonus marks included, divided by the sum of `max`
over the regular marks that are left. The `max` of a bonus assignment is not part of that sum. A result above 100 percent is
set to 100 percent.

A category in which the student has no regular marks has no result, even if there are bonus marks.

## Total and grade

The total is the weighted average of the results of the categories that have one, using their weights. If no category has a
result, there is no total and no grade.

The grade is the best one whose `from` is not above the total.

For each category whose result is below its `minimum`, the grade is then lowered by one step to the next worse grade, but
never beyond the last grade. A category without a result does not lower it.

## Output

A list with one entry per student, in the order of `students`:

    {"student": str, "total": int or null, "grade": str or null,
     "categories": [{"name": str, "result": int or null, "dropped": [str, ...]}, ...]}

- `total` and `result` are in tenths of a percent, so 873 means 87.3 percent. They are rounded to the nearest whole number of
  tenths, and an exact half is rounded up. They are `null` where there is no total or no result.
- `categories` has one entry for each category, in the order of the input.
- `dropped` holds the ids of the dropped assignments, in the order of `assignments`.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
