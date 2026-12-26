# uptime_report

**Rounds used:** 1 of 3. The tool counts it as done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both
right solutions pass on all 40. Nothing was changed after the round.

**Bugs that still get past, seeds of 40**

| | 5 inputs, targeted / hardened | 20 inputs | 50 and 200 |
|---|---|---|---|
| join_before_discard | 9 / 16 | 0 / 0 | 0 / 0 |
| join_limit | 4 / 10 | 0 / 0 | 0 / 0 |
| maintenance_shapes_incidents | 2 / 15 | 0 / 0 | 0 / 0 |
| notice | 1 / 10 | 0 / 0 | 0 / 0 |
| report_end | 0 / 3 | 0 / 0 | 0 / 0 |
| size_of_the_quorum | 0 / 2 | 0 / 0 | 0 / 0 |
| window_end | 3 / 19 | 0 / 2 | 0 / 0 |

**Properties on one output**
- Kind 1: keys, types, number and order of months; availability from 0 to 100000; excused at most `allowance`; null only if nearly all of
  a month is excused; no more incidents than reports; overall between the lowest and highest month, null only if all months are.
- Kind 1, one bound only: availability and overall never above the share that the output's own `down` and `excused` leave.
- Kind 2: excused and down fit into the month; excused at most the windows' minutes; down at most what reports and joins can make.

**Changes, all kind 3** (up to 3 per input)
- `added`: new incidents and windows away from everything else. Two stretches exactly `join_gap` apart are one incident, a minute further
  apart two; a window announced exactly `notice` hours before adds its minutes, up to the allowance; the down time grows to match.
- `same`: edits without effect, all at once: order, reports and windows cut or repeated in part, new probe names, two names per probe with
  quorum 2q - 1, too few probes, an incident a minute too short, a window announced a minute late, things outside the report.
- `only` / `wider`: a month keeps its entry when other months are left out or added; the overall value of one month is that month's.
- `lower`: a lower allowance cuts the excused minutes to it; incidents stay; down time grows by at most the minutes no longer excused.
- `blanket`: a month wholly under valid maintenance has no down time and no availability; other months lose nothing.

**What no allowed property could catch**
- No bug of set A is left over.
- An availability that is too low (rounded too far down, wrong scale) is only bounded from above; the exact value would be working it out.
  So the hardened grader sees it only where a change shows it. The same holds for a wrong overall value that is too low.
- A mistake that treats an input and its changed form alike, for instance about which minutes are excused when the allowance runs out in
  the middle of a new window: only bounds are given there.

**For the reviewer:** the closest calls are the two upper bounds on availability (they use the formula, on the output's own numbers, as one
bound), and `added`, which gives exact differences but only for incidents and windows that the change itself put in.

**Deviations**
- The round took about 2 minutes, not 1. Most of it is `minute_sets` on inputs with week-long reports.
- Besides the tool, throwaway scripts in `scratch/` ran the two right solutions on 7,500 more inputs (6,000 of mine, 1,500 plain random)
  and their changes. No property rejected `overlap_counting`, and every changed input was allowed. No wrong solution was run
  outside the round.

**Anything seen outside this folder:** no file of the repository. The session had loaded the project's `CLAUDE.md` by itself (general
rules of the study, nothing about this task's hidden solutions). Two outputs of my own commands were stored by the shell tool in its own
folder; I read one of them back there.
