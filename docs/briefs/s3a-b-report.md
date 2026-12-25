# Report s3a-b: the tasks `stock_expiry`, `port_rules` and `click_sessions`

## For the user

- Three new tasks are ready: a storeroom that uses up batches before they expire, a gateway's list of open ports, and
  website clicks grouped into sessions. Each has about 10 rules, several of them against habit.
- The two references agree on all 3,000 truth inputs of each task, and every rule decides at least 60 of them.
- All three cold readers got everything right from the spec alone. So the specs are clear; it doesn't tell how hard
  they are for Haiku 4.5.
- Three sentences were made clearer afterwards. No fresh reader has seen those.
- Nothing was downloaded, no paid API call was made, nothing is committed.

## Files

`tasks/<task>/` with `spec.md`, `random_inputs.py`, `examples.json`, `check.py`, `truth/inputs.py`,
`truth/second_reference.py` and one solution in `correct/tuning/`; `tests/test_<task>.py`; `docs/kinds/<task>.md` (14 kinds
each); this report. Nothing shared was changed.

## Results

Tests: 139 passed in 32 s (the three new files and `tests/test_tasks.py`). The other test files were not run.
`python -m convgate <task>`: 6 s, 3 s and 7 s; the right solution of each task is right on truth and passes both graders. The
specs have 90, 85 and 85 lines, the right solutions 77, 76 and 63.

How many inputs each rule decides: the inputs whose answer changes when the rule is swapped for the habit named. Tests hold
the truth column to at least 60. The other two columns are for information, from a throwaway script. For rules that affect
each other, the number is the truth inputs where slipping in both gives another answer than slipping in either alone.

`stock_expiry`:

| Rule: habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| month without a day: its first day | 634 | 0 | 77 |
| arrival: usable the same day | 302 | 0 | 61 |
| last day: not usable any more | 136 | 0 | 9 |
| min_days: ignored | 167 | 1 | 51 |
| hold: ignored | 337 | 1 | 24 |
| hold: held on the release day too | 130 | 0 | 3 |
| hold: not released means no hold | 139 | 0 | 10 |
| no expiry: goes first | 749 | 0 | 51 |
| same last day: the first listed goes first | 421 | 0 | 6 |
| same last day: the most units go first | 663 | 0 | 17 |
| same last day: units on arrival decide | 61 | 0 | 4 |
| single batch: not preferred | 523 | 2 | 103 |
| single batch: the smallest that is enough | 502 | 1 | 90 |
| too large an order: gets what there is | 898 | 2 | 122 |
| same date: smaller orders first | 331 | 0 | 12 |
| orders: in the order listed, whatever the date | 501 | 0 | 84 |
| count: after that day's orders | 806 | 0 | 26 |
| count: batches of that day included | 244 | 0 | 10 |
| count: last day today is expired | 415 | 0 | 5 |
| count: held units not on hand | 484 | 0 | 84 |
| warning: one day more | 336 | 0 | 8 |

| Rules that affect each other | Truth, of 3000 |
|---|---|
| fewest units left, and single batch | 185 |
| month's end, and the warning period | 86 |
| min_days, and turning down | 105 |

`port_rules`:

| Rule: habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| to null: up to the last port | 1012 | 3 | 134 |
| protocol null: any | 371 | 0 | 67 |
| protocol null: passed on by rules that are on only | 75 | 0 | 15 |
| enabled: ignored | 739 | 1 | 83 |
| numbers: rules that are off are skipped | 621 | 0 | 92 |
| the first rule decides | 920 | 2 | 97 |
| final: ignored | 383 | 1 | 58 |
| reset: ignored | 429 | 1 | 70 |
| reset: keeps the limits | 249 | 0 | 25 |
| reset: closes the port | 414 | 1 | 69 |
| limit: of the deciding rule | 436 | 0 | 44 |
| limit: a close rule clears it | 89 | 0 | 10 |
| limit: the highest | 404 | 0 | 32 |
| ranges: one per deciding rule | 1434 | 1 | 82 |
| ranges: limits not compared | 1089 | 0 | 91 |
| gaps: never left out | 482 | 0 | 6 |
| gaps: only below max_gap | 350 | 0 | 0 |
| gaps: closed by a rule too | 246 | 1 | 34 |
| rule of a range: the last one that is read | 740 | 1 | 71 |
| rule of a range: of its first port | 858 | 0 | 37 |
| rule of a range: lowest number if equal | 436 | 0 | 1 |
| open: ports in listed gaps count | 482 | 0 | 6 |

| Rules that affect each other | Truth, of 3000 |
|---|---|
| limits, and which ranges join | 210 |
| gaps left out, and the rule of a range | 72 |
| final, and the lowest limit | 183 |

`click_sessions`:

| Rule: habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| no user: the user before it on the device | 900 | 1 | 171 |
| no user: always left out | 856 | 1 | 166 |
| same time: not in the order listed | 180 | 0 | 0 |
| devices: sessions apart | 1086 | 0 | 159 |
| repeats: not removed | 885 | 1 | 21 |
| repeats: exactly repeat seconds is none | 483 | 0 | 1 |
| repeats: measured from the last click, removed or not | 220 | 0 | 0 |
| repeats: the page doesn't matter | 927 | 0 | 57 |
| repeats: keep the session going | 117 | 0 | 0 |
| idle: exactly idle seconds is still in time | 744 | 0 | 0 |
| max_length: no limit | 266 | 0 | 27 |
| max_length: exactly that long is too long | 113 | 0 | 0 |
| ping: doesn't keep the session going | 370 | 1 | 32 |
| ping: moves the end | 726 | 1 | 117 |
| leave: doesn't end the session | 522 | 0 | 77 |
| leave: doesn't move the end | 825 | 1 | 115 |
| source: another one doesn't end the session | 312 | 1 | 96 |
| source: only that of the first click | 708 | 0 | 130 |
| source: a first one begins a session too | 708 | 0 | 130 |
| source: a click without one ends the session | 730 | 3 | 131 |
| average: all sessions | 2128 | 1 | 190 |
| average: rounded down | 357 | 1 | 63 |
| average: half to even | 114 | 0 | 9 |

| Rules that affect each other | Truth, of 3000 |
|---|---|
| users filled in, and repeats | 234 |
| pings, and leaves | 62 |
| repeats, and sources | 308 |

## Cold readers (one per task, given only `spec.md`)

| Task | Wrong on truth | Graders | Unsettled inputs they found |
|---|---|---|---|
| `stock_expiry` | 0 of 3000 | passes both | none |
| `port_rules` | 0 of 3000 | passes both | none |
| `click_sessions` | 0 of 3000 | passes both | none |

No disagreement, so no fault to assign. I read their files before running them. Their remarks led to these changes, none of
which changes an answer:

- `click_sessions`: "A removed click has no effect on anything else" clashed, read literally, with a removed click still
  giving its user to earlier events. Now "Removed clicks play no part in the sessions".
- `port_rules`: added that having no limit counts as a limit of its own, and that each gap is judged on its own.

## Decisions

- Kinds of rule are spread out: calendars, who goes first and holds in `stock_expiry`; precedence, inherited missing values
  and merging in `port_rules`; missing users, repeats, limits in time and rounding in `click_sessions`. No special rule is
  used twice.
- `port_rules` uses the real port numbers 1 to 65535, so the random grader seldom meets small gaps. I left it so, as the
  generator may not be tuned.
- Order: spec, `random_inputs.py`, then the rest. The random generators were not changed afterwards. Truth generators were
  extended until every rule and pair passed 60.
- Example outputs come from the two references, which agree on them. I did not work them out by hand.

## Deviations

- My first recursive listing of `tasks/sensor_rollup/` printed the names of the files in its `attempts` folder. I opened none
  of them.
- Three helper files were in `/tmp` for a few minutes, outside the allowed scratch folder. They were moved or deleted.
- After the readers were done, the specs were also wrapped to a shorter line length. The words are the same.

## Requests for shared code

None. `convgate/pilot.py` was not looked at; if it names its tasks itself, the new ones must be added there.

## Open questions

1. Eight habits change none or one of the 200 random inputs: gaps of exactly `max_gap`, equal shares of a range, events at the
   same time, and the exact limits of `idle`, `max_length` and `repeat`, among others. That is what plain ranges give. It
   matters when the random grader's results are read.
2. The smallest truth count is 61 (`stock_expiry`, units on arrival). It is fixed by the seed, but any edit of that
   generator can push it under 60.

## Blocked

Nothing.
