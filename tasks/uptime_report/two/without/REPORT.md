# uptime_report

Rounds used: 1 of 3. Both right solutions pass on 40 of 40 seeds at every size, for both graders. Rereading the spec after the
round found nothing to change. No wrong solutions were there or were written, so how much the files catch is not measured.

## Properties in `check`

| Property | Kind |
|---|---|
| exact keys, one entry per month, integers, `YYYY-MM`, 0 to 100000 or null | 1 |
| months ascend and begin with `first_month` | 1 |
| excused at most the allowance, and at most the window minutes in the month | 1 |
| excused + down fit in the month | 2 |
| incidents at most the number of different report starts in the month | 1 |
| down at most report minutes / quorum plus the possible gaps | 1 |
| several incidents in a month need at least min_length minutes each, the last one excepted | 1 |
| no down time before any incident can have begun | 1 |
| null only without service time | 1 |
| availability never above the exact share (upper bound only) | 1 |
| overall between the lowest and highest month (only if these differ) | 1 |

## Changes (all kind 3), four for almost every input

- **Outages added** in free places, also across month ends: two stretches exactly join_gap apart, two one minute further apart,
  exactly min_length, one minute less (no effect), one longer. One probe often reports twice. Incidents and down rise by what
  was added, and availability falls by its share.
- **Planned outage added**: an outage and a window on it, announced exactly in time, after all other windows of the month; also a
  window announced one minute too late. The incident counts, excused rises up to the allowance, the earliest minutes first.
- **Written differently**, no effect: order, probe names, cut or partly repeated reports and windows, announcements moved to the
  limit, a late window, one more probe with a quorum one higher, min_length 0 or 1, a shift by a multiple of 4 years.
- One of: **limit lifted** (sometimes with a whole month planned: null), **maintenance dropped**, **months moved**.

## What no allowed property catches

- An availability that is slightly too low, such as an exact whole number that comes out one lower through floating point. Pinning it
  from below would fix the value. The fall after an added outage catches only some of these cases.
- A service time taken wrongly only where excused minutes change: availability then has just the upper bound.
- A number instead of null without service time, in the unchanged input. It is caught only when a change plans the whole month. A
  wrong overall null is likewise seen only when a report of one month is planned.
- Which minutes of already present, overlapping windows are excused at the limit is only bounded; the exact test is on added windows.

## Points for the reviewer

- "Planned outage added" and "outages added" work out the effect of the added items, not the answer: they use the old output.
- The upper bound on availability uses the output's own excused and down and the length of the month.
- `_rewrite` applies the notice rule to choose announcements that stay on the same side of it.

## Deviations

- None from the rules. `scratch/stress.py` runs the two right solutions on 2100 inputs, 1200 of them with extreme sizes and the years 2000
  and 2099: every changed input was allowed, and no right answer was rejected.
- A `--right` run took about 85 seconds, somewhat more than the minute named.
- `check.py` was not opened.

Outside this folder: I opened nothing. The session showed me the project's and the user's CLAUDE.md by itself; they describe the
study in general and name no wrong solutions of this task.
