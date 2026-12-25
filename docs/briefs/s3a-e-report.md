# Report s3a-e: the tasks `trailing_stats`, `room_bookings` and `irrigation_plan`

## For the user

- Three new tasks are ready: statistics over a sliding time window, room bookings that repeat and clash, and a watering plan
  for a garden. Each has about 10 rules, several of them against habit.
- Both references agree on all 3,000 truth inputs per task, and every rule decides at least 60 of them (the lowest: 67).
- **All three cold readers got everything right**, from the spec alone, at the first try. So the specs are clear. It says
  nothing about how Haiku 4.5 will do, because the readers were stronger models.
- One reader found a small gap in `room_bookings`. I closed it with one sentence; no fresh reader has seen that sentence.
- Nothing was downloaded, no paid API call was made, nothing is committed.

## Files

`tasks/<task>/` for each task, with `spec.md`, `random_inputs.py`, `examples.json`, `check.py`, `truth/inputs.py`,
`truth/second_reference.py` and one solution in `correct/tuning/`. Plus `tests/test_<task>.py`, `docs/kinds/<task>.md` (14 kinds
each) and this report. Nothing shared was changed.

## Results

Tests: 173 passed in 80 s (the three new files and `tests/test_tasks.py`). The other test files were not run.
`python -m convgate <task>`: 11 s for `trailing_stats`, 18 s for `room_bookings`, 4 s for `irrigation_plan`, with other
builders at work on the same PC. The one right solution of each is right on truth and passes both graders. The specs have 92,
96 and 105 lines, the right solutions 48, 75 and 81.

How many truth inputs each rule decides: the inputs whose answer changes when that rule is swapped for the habit named after
the colon. The last two columns show the graders' own inputs, for information (from a throwaway script, not in the repo).

`trailing_stats`:

| Rule: changed to | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| window: a sample at t - span is out | 1411 | 1 | 26 |
| window: holds the sample itself and others at its time | 2879 | 3 | 194 |
| window: holds others at the same time, not itself | 2296 | 1 | 44 |
| restart: ignored | 921 | 1 | 110 |
| restart: cuts the window of a sample at its own time | 749 | 0 | 4 |
| restart: samples at its time are cut off too | 766 | 0 | 4 |
| min_samples: missing ones not counted | 372 | 0 | 61 |
| max_missing: ignored | 1073 | 1 | 74 |
| max_missing: must be fewer | 807 | 2 | 73 |
| trim: never | 607 | 0 | 52 |
| trim: at trim_over values already | 391 | 0 | 43 |
| trim: missing ones counted | 186 | 0 | 35 |
| trim: every copy of the highest and lowest | 464 | 0 | 8 |
| mean: halves to even | 531 | 1 | 65 |
| mean: halves away from zero | 1016 | 2 | 96 |
| mean: halves up | 540 | 1 | 81 |
| mean: rounded down | 1131 | 1 | 93 |
| rank: equal values have the first place | 1436 | 1 | 31 |
| rank: from the lowest | 2160 | 3 | 144 |
| rank: trimmed values not counted | 927 | 1 | 48 |
| flag: only above the limit | 731 | 1 | 9 |
| flag: only upwards | 862 | 0 | 91 |
| flag: compared with the exact mean | 183 | 0 | 1 |
| flagged samples: stay in later windows | 1197 | 2 | 107 |
| flagged samples: left out of later windows altogether | 1197 | 2 | 107 |
| order: earliest first | 2754 | 3 | 190 |
| order: equal times reversed too | 1162 | 0 | 16 |

`room_bookings`:

| Rule: changed to | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| weekly: weeks counted from first, not from its Monday | 499 | 0 | 83 |
| weekly: every ignored | 623 | 1 | 109 |
| monthly: last day of a month without that day | 89 | 0 | 0 |
| monthly: every ignored | 150 | 0 | 53 |
| stop: is a date of the series too | 702 | 0 | 8 |
| stop: also ends moved bookings | 262 | 0 | 1 |
| times: ignored | 666 | 1 | 30 |
| times: skipped dates not counted | 100 | 1 | 3 |
| times: counted from the start of the period | 569 | 1 | 26 |
| skip and move: the move wins | 158 | 0 | 0 |
| moves: ignored | 1304 | 2 | 12 |
| moves: of days that are no dates count too | 1189 | 0 | 115 |
| closed: checked before the move | 204 | 0 | 1 |
| closed: ignored | 566 | 1 | 19 |
| period: checked before the move | 597 | 0 | 9 |
| period: to is not in it | 1392 | 0 | 34 |
| gap: ignored | 309 | 1 | 0 |
| gap: exactly the gap is too little | 419 | 0 | 0 |
| clash: only between bookings of one day | 165 | 0 | 0 |
| priority: lowest number first | 775 | 1 | 8 |
| priority: ignored, earliest start first | 814 | 1 | 7 |
| equal priority: moved ones not behind | 124 | 0 | 0 |
| equal priority: earliest start before place in the list | 470 | 0 | 2 |
| equal priority: by id, not by place in the list | 244 | 1 | 0 |
| one series: by the day after the move | 222 | 0 | 0 |
| refused bookings block too | 287 | 0 | 0 |
| blocked_by: the one granted first | 67 | 0 | 0 |
| output: equal entries by id | 321 | 0 | 0 |
| output: room not compared | 141 | 0 | 0 |

`irrigation_plan`:

| Rule: changed to | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| rain day: only above the limit | 792 | 0 | 37 |
| delay: off days counted | 205 | 0 | 17 |
| delay: rain on an off day ignored | 155 | 0 | 18 |
| delay: the rain day is the first of its days | 688 | 1 | 95 |
| delay: added to what is left | 111 | 0 | 6 |
| delay: rain during a delay ignored | 247 | 0 | 22 |
| next due: counted from the due day | 1123 | 1 | 117 |
| not watered: due again an interval later | 1478 | 2 | 131 |
| percent: rounded down | 1258 | 0 | 176 |
| percent: applied after the rain | 579 | 2 | 109 |
| rain: covered zones too | 728 | 2 | 72 |
| rain: not the current day | 1047 | 1 | 84 |
| rain: the day of the last watering too | 750 | 1 | 73 |
| rain: only the current day | 1209 | 2 | 120 |
| min_run: exactly that long is too short | 546 | 0 | 9 |
| min_run: only runs of nothing are skipped | 724 | 1 | 58 |
| skipped: stays due | 889 | 1 | 100 |
| skipped: rain still counts later | 552 | 1 | 76 |
| order: not by due day | 775 | 1 | 68 |
| order: shorter first | 1847 | 3 | 131 |
| order: length not compared | 1517 | 3 | 104 |
| order: equal zones by name | 653 | 0 | 0 |
| start: may be before one already placed | 266 | 1 | 25 |
| limits: only max_zones | 902 | 2 | 85 |
| limits: only max_flow | 711 | 1 | 29 |
| limits: max_flow must not be reached | 330 | 1 | 11 |
| limits: a zone still runs at its last minute | 1549 | 3 | 116 |
| close: a run must end before it | 606 | 0 | 3 |
| close: only the start counts | 903 | 0 | 41 |
| put off: ends the day | 553 | 0 | 24 |

Rules that affect each other, and how many truth inputs show it (tested, at least 60 each):

| Task | Case | Truth inputs |
|---|---|---|
| `trailing_stats` | flagged samples make a later window unusable | 754 |
| `trailing_stats` | a missing sample is needed to reach min_samples | 372 |
| `trailing_stats` | trimming changes which samples are flagged | 121 |
| `room_bookings` | a move saves a booking from a closed day | 80 |
| `room_bookings` | a move brings a booking into the period | 306 |
| `room_bookings` | a moved booking is held on stop or later | 262 |
| `room_bookings` | a booking clashes with one of its own series | 527 |
| `irrigation_plan` | an off day falls into a delay that goes on after it | 393 |
| `irrigation_plan` | a zone is put off and a later one still runs | 553 |
| `irrigation_plan` | a zone put off is first in line on a later day | 629 |
| `irrigation_plan` | a skipped zone runs later | 529 |

## Cold readers (one per task, given only a copy of `spec.md`)

| Task | Wrong on truth | Graders | Unsettled inputs they found |
|---|---|---|---|
| `trailing_stats` | 0 of 3000 | passes both | none |
| `room_bookings` | 0 of 3000 | passes both | one, see below |
| `irrigation_plan` | 0 of 3000 | passes both | none |

There was no disagreement to settle. The gap in `room_bookings` was the spec's fault: it didn't say whether an entry in `moves`
that keeps the day and the start makes the booking a moved one, which decides who goes first. The reader took the meant
reading. The spec now says: "It is then a moved booking, even if its day and start stay the same." No other spec
sentence changed. I read the readers' files before running them on this PC.

## Decisions

- `trailing_stats`: the window leaves out the sample's own time. A flagged sample counts as missing later on, so a mistake
  in one rule can spread to later entries.
- `room_bookings`: bookings on closed days or outside the period vanish before clashes are settled, so the day before the
  period blocks nothing.
- `irrigation_plan`: days are numbers, not dates, because `room_bookings` already covers the calendar.
- Every answer is exact: integers, strings, booleans and nulls. No answer depends on a float.
- The kinds were listed from the specs, after the references were written. They don't say which are likely.
- Example outputs come from the two references; I didn't work them out by hand.

## Deviations

- After the first count I aimed the truth generator of `room_bookings` better, because three rules decided too few inputs
  (36, 1 and 39). The random generators were not changed after they were written.
- The tests count a rule's inputs by comparing answers directly instead of through `check`, which is faster and means the same here.
- The reader of `room_bookings` read the spec before the added sentence, and no second round was run.
- In my listing of the repo's files I saw the names of the files I may not open. I opened none of them.

## Requests for shared code

None. `convgate/pilot.py` was not opened; if it names its tasks itself, the new ones must be added there.

## Open questions

1. In `room_bookings` the random grader hardly ever meets a clash: 12 of the 29 changed rules change none of its
   200 answers. That follows from plain ranges, and I didn't tune it. Is such a weak random grader fine for this task?

## Blocked

Nothing.
