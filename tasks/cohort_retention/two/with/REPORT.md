# cohort_retention: report

**Rounds used:** 1 of 3. Every bug of set A passes on 0 of 40 seeds at 200 inputs for both graders, and both right solutions
pass on all 40. The files were not changed after the round.

## Bugs that still get past, out of 40 seeds

| Bug | targeted, 5 / 20 / 200 inputs | hardened, 5 / 20 / 200 inputs |
|---|---|---|
| cohort_size | 3 / 0 / 0 | 14 / 0 / 0 |
| cohort_week | 0 / 0 / 0 | 0 / 0 / 0 |
| rate | 18 / 3 / 0 | 18 / 3 / 0 |
| retained_unobserved | 0 / 0 / 0 | 1 / 0 / 0 |
| weeks_between | 0 / 0 / 0 | 0 / 0 / 0 |
| whole_day_observed | 0 / 0 / 0 | 15 / 0 / 0 |
| written_offset | 0 / 0 / 0 | 0 / 0 / 0 |

At 50 inputs all are 0.

## Properties

In `check`, all kind 1: keys, types and days of the entries; weeks are Sundays, consecutive, not after the end of observation;
first and last cohort have users; no more users in all than users with an activity event; `observed` never exceeds `users` or
an earlier day's `observed`; `retained` <= `observed`; no rate without observed users, and a rate with them; the rate is never
above retained / observed.

Changed inputs, 3 for each generated input (the first two always, if they fit, and one of the other three):

- **same report** (3): other written offsets, other order, events of other types, events at or after the end, a second copy of
  a return, users without activity, `observed_until` replaced by closing events. The report must stay equal.
- **added users** (3): users built from a stated effect (week, days observed, days with a return). Counts must grow by exactly
  that and nothing else may change. The effect is carried in the name of the change. Also the direction of the rate, and the
  rate where the added users (1 or 8) are the only ones observed.
- **moved by weeks** (3): times and own offsets move together, and `days` changes. Cohorts move by whole weeks; the entries of
  the days in both inputs stay.
- **every event twice** (3): on day 0 everyone observed is retained; the rest stays.
- **other clocks** (2): all times move and own offsets change. Totals over all weeks stay.

## For the reviewer: the closest calls

- "No rate without observed users" and "a rate with them" are two comments, but together they say when `rate` is null.
- "Added users" states the whole effect of an added user, and for a day with only added users this fixes the rate (all,
  nothing, or eighths). It is meant as the kind 3 exception.
- The upper bound on the rate is one-sided on purpose. The matching lower bound would pin the field, so it is left out.

## What no allowed property could catch

- Nothing in set A. Beyond it: a rate that is slightly too low, such as one basis point from a floating-point error, passes all
  the properties unless it shows on the added users' own rates. The targeted grader sees it if the input holds such a share.

## Deviations

- None from the brief. A scratch script (`scratch/fuzz.py`) ran only the two right solutions, on 1500 inputs at the limits of the
  spec and 800 generated ones: all changed inputs were allowed and no property rejected a right answer.

**Outside this folder:** I opened no project files outside it. The instructions loaded into my session included the project's and the
user's CLAUDE.md, which describe the experiment in general terms (that sets B and C exist) but not their contents. One long output
of my own `cat` was saved by the harness outside the folder; I did not open it.
