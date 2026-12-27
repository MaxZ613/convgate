# uptime_report

Rounds used: 1 of 3. Done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right solutions pass on all 40.

## Bugs that get past (seeds of 40)
| Bug | targeted, 20 | hardened, 20 | either, 200 |
|---|---|---|---|
| join_before_discard | 1 | 1 | 0 |
| the other six | 0 | 0 | 0 |

At 5 inputs (targeted / hardened): join_before_discard 18/20, join_limit 7/9, maintenance_shapes_incidents 5/15, notice 3/14,
window_end 6/12, report_end 0/0, size_of_the_quorum 0/0.

## Properties
`check`, one output:
- Kind 1: exact keys, types, one entry per month, month names well formed, rising, starting with `first_month`.
- Kind 1: excused at most the allowance and the window minutes in the month; excused + down at most the month.
- Kind 1: incidents of a month at most the reports that start in it.
- Kind 1: `null` only without service time (one direction only); availability never higher than the down time allows
  (rounded down); overall between the lowest and the highest month.
- Kind 2: up time (from the availability) + down time = service time, with 2 minutes a month of slack, for months and overall.

`changes` / `compare`, all kind 3. Each generated input gets the first three where they fit, and one of the last four:
- incidents added: isolated new incidents (exactly `quorum` probes; exactly `min_length`; pieces with exactly `join_gap` or one
  minute more between them; over a month's edge). Incidents and down time grow by just these, excused stays.
- maintenance added: windows announced exactly `notice` hours before, later than all others of their month, mostly on a new
  incident. Excused grows by their minutes as far as the allowance has room, down time by the incident less those.
- nothing added: late windows, repeated or split reports and windows, too short or too few-probe outages, incidents just outside
  the months, new order of both lists. The output stays the same.
- other months: the entries of shared months stay; overall of a single month is that month's availability.
- other allowance: incidents stay, excused is cut to a lower allowance, down time moves by no more than excused does.
- month excused: windows over a whole month leave it no down time and no availability; incidents stay.
- looser limits: lower quorum or min_length, higher join_gap: no less down time, excused stays.
- On all but "other months": same month names; same excused and down gives the same availability, more down never a higher one.

For the reviewer, the closest calls: the kind 2 sum bounds availability from both sides (at least 4 values stay possible in a
month with full service time; with little service time the bound is loose), and "maintenance added" and "month excused" give the
exact change of a field, as a whole effect stated by the spec.

## What no allowed property catches
Set A: nothing was left. By reasoning only, not tried:
- An availability one thousandth too low (floating point on an exact share) fits the slack. Pinning it would be working it out.
  The targeted grader has inputs with exact shares for this.
- An error that is the same before and after a change and stays within the bounds, such as a wrong treatment of reports that is
  specific to busy places.

## Checks
A right solution (overlap_counting) also passed all properties, and all changed inputs were allowed, on 5500 further inputs:
1500 targeted, 1500 plain random, 2500 wide-ranging (12 months, 60 reports, 30 windows, years 2000 and 2099, limits at their
extremes). Script: `scratch/stress.py`. No wrong solution was written or run outside the round.

## Deviations and things seen outside this folder
- Outside this folder I opened nothing. The project's and the user's CLAUDE.md were in my context from the start; the project's one
  describes the experiment in general (sets A, B, C) but shows no solutions.
- The harness saved one long output of mine (files of this folder) outside it; I did not open that copy and read the files again here.
- `--right` took about 80 seconds, a little over the minute the brief asks for.
