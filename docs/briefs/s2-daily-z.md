# Brief s2-z: the task `daily_z` (several conventions that interact)

Follow `s2-task-common.md`. Difficulty: hard, because the rules interact, never because the spec is vague.

Input: `{"events": [{"at": str, "value": int}], "first_day": "YYYY-MM-DD", "last_day": "YYYY-MM-DD", "lookback": int}`,
with `at` as `YYYY-MM-DDTHH:MM:SS` plus `Z` or `+HH:MM` / `-HH:MM`, and `lookback` at least 2.

Output: a list with one entry per calendar day from `first_day` to `last_day`, both included: a number or `null`.

- A day's total is the sum of `value` over its events. Days are calendar days in UTC.
- Day `d`'s baseline is the totals of the `lookback` calendar days before `d`, not including `d`. Days with no events are
  left out of it: they aren't zeros, and no earlier day takes their place. Events before `first_day` do count.
- The entry is `(total of d - mean of the baseline) / sample standard deviation of the baseline`, with `n - 1` in the
  denominator.
- The entry is `null` if `d` has no events, if the baseline has fewer than 2 totals, or if its standard deviation is 0.

Open choice: rounding. The check accepts any number within `1e-6 * max(1, |exact value|)`; the spec says so. `2` and
`2.0` are the same; `true`, strings and NaN are not numbers.

Bound the sizes so that every reasonable float formula stays well inside the tolerance and gets exactly 0 for equal
totals; show that in the report. Don't rely on it: the second reference uses exact arithmetic (`fractions`) to decide
whether the deviation is 0.

Truth inputs must be heavy on: offsets that move an event across a day edge; gaps inside the baseline; exactly 0, 1 and 2
baseline totals; events exactly `lookback` and `lookback + 1` days before; equal totals; a day whose events sum to 0
(it has events, so it counts); `first_day` itself needing earlier days.
