# Kinds of mistake: `grade_book`

From `tasks/grade_book/spec.md` alone. One row per kind; the order means nothing.

| Kind | Rule it breaks | The mistake |
|---|---|---|
| `excused_mark` | Excused work is left out, whatever its entry says | It counts as 0, or its points count, or it uses up a drop. |
| `missing_work` | Missing work counts as 0 if it was due before `as_of`, and is left out otherwise | It is always left out, always 0, or already 0 on the due date. |
| `late_base` | Each day late costs `late_percent` percent of `max` | The percentage is taken of the points, or only once however late the work is. |
| `late_limit` | The deduction is at most half of the points given | It can take all points, or the limit is half of `max`. |
| `drop_measure` | The lowest marks are found by points after the deduction, as a share of `max` | They are compared by plain points, or by the points before the deduction. |
| `drop_tie` | Equal shares: the higher `max` is dropped first, then the first in `assignments` | Another one of the equal marks is dropped. |
| `drop_limit` | One regular mark is always kept, and all others go if `drop` is large enough | All marks are dropped, or none if there are too few. |
| `category_average` | A result is the sum of points divided by the sum of `max` | The shares of the marks are averaged, each counting equally. |
| `bonus_use` | Bonus points are added without their `max`, and bonus marks are never dropped | The `max` is added too, or bonus marks take part in dropping. |
| `result_limit` | A result above 100 percent is set to 100 percent | It stays above 100, or only the total is limited. |
| `empty_category` | A category without regular marks has no result and no weight in the total | It counts as 0 or 100 percent, or its bonus points give it a result. |
| `early_rounding` | Results are exact until the output | Rounded results go into the total, or a rounded value is compared with `from` or `minimum`. |
| `half_tenth` | An exact half of a tenth is rounded up | It goes to the even tenth, or everything is rounded down. |
| `minimum_steps` | Each category below its `minimum` lowers the grade by one step, down to the last | The grade falls once at most, to the bottom, or also for a category exactly on its `minimum`. |
