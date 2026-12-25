# Report s3a-c: the tasks `uptime_report`, `survey_scale` and `version_pick`

## For the user

- Three longer tasks are ready: monthly availability of a service, scores of a questionnaire, and an updater that picks a
  version.
- For each, two references written in different ways agree on all 3,000 truth inputs, and every rule decides at least 60.
- **All three cold readers got everything right** from the spec alone. So the specs look clear. Whether the tasks are
  hard enough for Haiku 4.5 is not known: the readers were stronger models.
- Some rules are almost never touched by the graders' random inputs, such as a flat answer sheet. That was left as it is.
- Nothing was downloaded, no paid API call was made, nothing is committed.

## Files

`tasks/<task>/` with `spec.md`, `random_inputs.py`, `examples.json`, `check.py`, `truth/inputs.py`,
`truth/second_reference.py` and one solution in `correct/tuning/`; `tests/test_<task>.py`; `docs/kinds/<task>.md` with 14
kinds each. Nothing shared was changed.

## Results

Tests: 147 passed in 63 s (the three new files and `tests/test_tasks.py`). The other test files were not run.
`python -m convgate <task>` takes 8, 4 and 4 s; the one right solution of each task is right on truth and passes both
graders. The specs have 90, 88 and 91 lines, the right solutions 86, 58 and 68.

How many inputs each rule decides: those whose answer changes when the rule is swapped for the habit named. The last two
columns are for information and come from a throwaway script, not in the repo.

`uptime_report`:

| Rule: the habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| reports: end left out | 2103 | 3 | 141 |
| quorum: any probe is enough | 791 | 2 | 134 |
| quorum: reports counted, not probes | 303 | 0 | 72 |
| quorum: more than quorum | 2259 | 3 | 141 |
| join: never | 413 | 1 | 24 |
| join: only below join_gap | 285 | 0 | 2 |
| join: minutes between are not down | 400 | 1 | 24 |
| short: kept | 650 | 1 | 27 |
| short: exactly min_length discarded too | 257 | 0 | 0 |
| short: discarded before joining | 207 | 0 | 2 |
| short: length without the excused minutes | 462 | 1 | 2 |
| maintenance: end included | 705 | 1 | 93 |
| notice: not checked | 637 | 1 | 71 |
| notice: exactly notice is too late | 954 | 0 | 0 |
| allowance: no limit | 1229 | 1 | 91 |
| allowance: for the whole report | 124 | 0 | 51 |
| allowance: nothing excused if there is more | 998 | 1 | 91 |
| service time: all minutes of the month | 232 | 1 | 105 |
| excused minutes are down time too | 806 | 2 | 34 |
| availability: rounded to the nearest | 1453 | 3 | 96 |
| incidents: counted in every month they touch | 617 | 1 | 17 |
| incidents: wholly excused ones not counted | 177 | 1 | 0 |
| overall: mean of the months | 840 | 1 | 89 |

`survey_scale`:

| Rule: the habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| reversed: highest + 1 - answer | 1411 | 1 | 102 |
| reversed: ignored | 2206 | 3 | 166 |
| out of range: counted as answers | 2018 | 2 | 163 |
| several sheets: always the last | 580 | 0 | 91 |
| several sheets: first of equally full ones | 919 | 0 | 106 |
| missing: only fewer than max_missing | 904 | 1 | 60 |
| missing: no limit | 655 | 2 | 59 |
| missing: limit for the whole sheet | 483 | 2 | 76 |
| missing: not replaced | 1566 | 1 | 133 |
| missing: replaced by the middle of the range | 1441 | 1 | 131 |
| score: half to even | 265 | 0 | 34 |
| score: rounded down | 732 | 0 | 92 |
| band: a cut belongs to the band above | 1289 | 3 | 43 |
| band: from the exact score | 84 | 0 | 3 |
| flat: after reversing | 667 | 0 | 0 |
| flat: more than flat_from | 608 | 0 | 0 |
| flat: only without missing answers | 375 | 0 | 0 |
| flat: kept in the statistics | 869 | 1 | 0 |
| flat: no scores | 869 | 1 | 0 |
| statistics: of the scores shown | 898 | 0 | 104 |
| variance: divided by n | 1840 | 3 | 178 |
| people: in the order of their first sheets | 618 | 1 | 123 |
| scales: in alphabetical order | 1217 | 1 | 153 |

`version_pick`:

| Rule: the habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| order: parts compared as text | 517 | 1 | 82 |
| order: missing parts lower than 0 | 855 | 1 | 15 |
| order: fix below the plain version | 721 | 1 | 19 |
| order: stages by the alphabet | 309 | 0 | 0 |
| order: no counter is 0 | 140 | 0 | 0 |
| from: V itself left out | 399 | 1 | 4 |
| below: V itself included | 330 | 1 | 7 |
| below: unfinished versions of V included | 163 | 0 | 0 |
| below: they are left out for every V | 212 | 0 | 0 |
| upto: V.x is higher than V | 210 | 1 | 12 |
| upto: written zeros ignored | 108 | 0 | 1 |
| not: the whole number | 97 | 0 | 1 |
| unfinished: always on offer | 933 | 1 | 120 |
| unfinished: never on offer | 499 | 1 | 0 |
| unfinished: any from limit opens all | 200 | 0 | 3 |
| withdrawn: always ruled out | 130 | 0 | 2 |
| withdrawn: not looked at | 575 | 1 | 68 |
| waiting: exactly wait days is enough | 717 | 0 | 2 |
| waiting: fix releases too | 204 | 1 | 12 |
| pick: the highest line | 273 | 1 | 51 |
| pick: only in the line of current | 223 | 1 | 30 |
| pick: may be lower than current | 515 | 0 | 78 |
| pick: lowest build of equal versions | 489 | 1 | 2 |
| offered: equal versions by build, highest first | 991 | 1 | 66 |
| offered: without those lower than current | 648 | 0 | 84 |

Rules that affect each other. An input counts if changing both rules gives an answer that differs from the right one and
from changing either alone:

| Task | Pair | Truth inputs |
|---|---|---|
| `uptime_report` | joining and the minimum length | 177 |
| `uptime_report` | last minute of a report and joining | 104 |
| `uptime_report` | late windows and the allowance | 792 |
| `survey_scale` | reversing and replacing missing answers | 1245 |
| `survey_scale` | rounding and the cuts | 367 |
| `survey_scale` | which sheet is used and who is flat | 112 |
| `survey_scale` | codes as answers and the limit on missing ones | 1662 |
| `version_pick` | unfinished versions opened by from and closed by below | 96 |
| `version_pick` | which releases are on offer and the lowest line | 202 |
| `version_pick` | parts that are not written and equal versions | 116 |

## Cold readers (one per task, given only the spec)

| Task | Wrong on truth | Graders | Unsettled inputs they found |
|---|---|---|---|
| `uptime_report` | 0 of 3000 | passes both | none |
| `survey_scale` | 0 of 3000 | passes both | none |
| `version_pick` | 0 of 3000 | passes both | none |

So no fault to assign. One remark changed a spec: in `uptime_report`, "the earliest `allowance` minutes of that month are
excused", read alone, could mean the first minutes of the calendar month. It now says "the earliest `allowance` of them". The
reader had chosen the meant reading. I read all three files before running them on this PC.

## Decisions

- `uptime_report`: reports include their end, windows don't; a minute is bad by quorum of different probes; stretches are
  joined, then short incidents discarded, then months cut; the allowance is per month; overall from summed minutes.
- `survey_scale`: the variance and mean are fractions in lowest terms, so no float tolerance is needed. The fullest sheet of
  a person is used, then the last. Scores are sums, not means.
- `version_pick`: the scheme is the spec's own. `fix` is above the plain version, a stage without counter has 1, `below`
  shuts out unfinished versions, and the pick stays in the lowest line possible.
- Specs have a few more than 10 rules if every tie and output order is counted.
- Order: spec, `random_inputs.py`, then the rest. The random generators were not changed afterwards.
- Example outputs come from the two references; I checked a few values by hand.

## Deviations

- The truth inputs of `version_pick` were extended three times after the first count: five rules decided fewer than 60
  (11 to 50). The threshold was not touched, and its cold reader was run again on the final inputs.
- Two of my own pairs for `version_pick` were replaced, because their counts stayed under 60. In each,
  the two changes can rarely add up to a third answer. The brief sets the 60 for rules; the pairs are my choice.
- The cold reader of `uptime_report` read the spec before the rewording above. No second reader was run.

## Requests for shared code

None. `convgate/pilot.py` names its tasks itself, so new ones must be added there.

## Open questions

1. No random input (of 200) decides any of the flat-sheet rules of `survey_scale`, because random answers are almost never all
   equal. The random grader will miss every such mistake. I take that as a fair result, not a fault. Is that right?
2. `uptime_report` in floats can round down wrongly. The spec says "worked out exactly", so that is a mistake, but I'd label
   it "another logic mistake", as for `daily_z`.

## Blocked

Nothing.
