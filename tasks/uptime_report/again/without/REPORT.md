# uptime_report

Rounds used: 1 of 3. A line by line rereading of the spec after it found nothing to change. Both right solutions pass both
graders on 40 of 40 seeds at 5, 20, 50 and 200 inputs, and on the plain random inputs.

Also tried (scratch/stats.py): 40 x 200 inputs from a third generator with extreme values (years 2000 and 2099, 60 reports,
30 windows, 7-day ranges, limits at 0 and the maximum). All changed inputs were allowed and one right solution
(overlap_counting) always passed the properties there; the other was not run on these.

## Properties of one output (`check`)

- 1: keys, types, one row per month, names in order from `first_month`; availability null or 0 to 100000.
- 1: excused <= allowance; down + excused <= minutes of the month.
- 1: n incidents in a month need at least n - 1 times min_length (and join_gap + 1 between them); incidents <= reports.
- 1: a null month has no down time and at least 28 days excused.
- 1: availability and overall are not above the share with the whole month as service time (upper bound only).
- 1: overall lies between the lowest and highest month, and is null only if all months are.
- 2: down <= minutes in reports plus one join_gap per report; excused <= minutes in windows.

## Changes (`changes`, `compare`), all kind 3

- no effect: reports and windows split into parts, too short incident, too few probes, late window, items just outside the
  report, new order, new probe names. The answer stays.
- other months: another range of months. Shared months stay the same.
- one incident / two incidents: stretches exactly join_gap / join_gap + 1 apart, far from the rest, often across a month
  limit, sometimes with a window on part of them. Known change of incidents, excused and down.
- quiet window / last window: a valid window (exactly `notice` hours) away from incidents / after the month's others.
- whole month: a month wholly excused, with allowance 50000.
- With the added incidents and windows: availability falls by at least a safe lower bound, or stays the same.

Each generated input gives at most 4 changes; those that don't fit are left out.

## What no allowed property catches

- An availability slightly too low, such as one lost thousandth from floating point where the share is exact. Catching
  it needs the formula. Only the targeted grader can see it (inputs with a service time of 40000 are there for that).
- Rounding to nearest in a month with many excused minutes: the upper bound uses the whole month and is loose there.
- Overall as the mean of the months is only seen when the times differ enough between months.
- Errors that need crowded reports (many probes handing over to each other) are seen only through "no effect" and "other
  months", since the added incidents stand alone.

## For the reviewer

Closest to the limit of the list: the upper bound on availability (with nothing excused it is one half of the rounding
rule; no lower bound is checked), overall between lowest and highest month (one value if the report has one month, or
if all months agree), and "whole month", whose result is stated directly by the spec.

## Deviations and outside access

- No wrong solutions were written or run.
- A first look at check.py and the tool was cut off; the harness saved that output in its own folder outside this one. I
  did not open it and reread the files here. I saw nothing else from outside, apart from the project instructions
  (CLAUDE.md) that the harness put in my context. They describe the study in general, no solutions or bugs.
- A --right run took 1 min 50 s, more than the minute the brief names. Making the inputs is a small part of that.
