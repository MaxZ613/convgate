# Report s3a-a: the tasks `library_loans`, `rota_handover` and `grade_book`

## For the user

- Three longer tasks are ready: due dates and late returns in a library, an on-call rota, and a course grade book.
- Two independent reference solutions agree on all 3,000 truth inputs per task, and every rule decides more than the 60
  inputs asked for.
- **All three cold readers got everything right** from the spec alone. So the specs can be understood. It says nothing about
  how often Haiku 4.5 slips.
- One reader found a sentence that could be read in two ways. I fixed it, with three smaller wording changes. No fresh reader
  has seen the final wording.
- While listing the pattern folder I saw the *names* of the files in its `attempts` folder. I opened none of them.
- Nothing was downloaded, no paid API call was made, nothing is committed.

## Files

`tasks/<task>/` for the three tasks, each with `spec.md`, `random_inputs.py`, `examples.json`, `check.py`, `truth/inputs.py`,
`truth/second_reference.py` and one solution in `correct/tuning/`; `tests/test_<task>.py`; `docs/kinds/<task>.md` with 14 kinds
each; and this report. Nothing shared was changed.

## Results

Tests: 176 passed in 104 s, in one run of the three new files, `tests/test_tasks.py` and `tests/test_end_to_end.py`. The other
test files were not run. `python -m convgate <task>` takes 5 s, 4 s and 8 s; the right solution of each task is right on truth
and passes both graders. The specs have 97, 89 and 98 lines, the right solutions 55, 69 and 64.

How many inputs each rule decides: those whose answer changes when the rule is swapped for the habit named. The last two
columns show the graders' own inputs, for information (from a throwaway script, not in the repo).

`library_loans`:

| Rule: habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| loan period: borrowing day not counted | 2194 | 0 | 177 |
| renewal period: request day not counted | 1039 | 2 | 135 |
| due date: not moved to an open day | 1769 | 2 | 128 |
| open_dates: ignored | 519 | 1 | 17 |
| closed_dates: ignored | 1036 | 1 | 87 |
| renewal: counted from the due date | 1579 | 2 | 168 |
| renewal: may shorten the loan | 530 | 0 | 93 |
| renewal: not counted if it changes nothing | 1062 | 0 | 118 |
| request after the due date: granted | 1027 | 0 | 106 |
| request on the due date: refused | 481 | 0 | 18 |
| max_renewals: ignored | 1322 | 0 | 132 |
| renewals: refused requests counted too | 2189 | 1 | 179 |
| reservation: ignored | 458 | 1 | 46 |
| reservation: blocks on the same day | 606 | 0 | 20 |
| reservation: blocks earlier requests too | 855 | 0 | 94 |
| return on a closed day: checked in that day | 853 | 0 | 63 |
| return on a closed day: not after today | 318 | 0 | 4 |
| overdue days: closed days counted | 1911 | 2 | 151 |
| overdue days: check-in day not counted | 1892 | 2 | 158 |
| items still out: not overdue | 976 | 0 | 131 |
| grace: exactly that many is too many | 385 | 0 | 27 |
| grace: always taken off | 1083 | 1 | 123 |
| suspension: starts at check-in | 1732 | 2 | 134 |
| suspension: runs beside the earlier one | 454 | 1 | 19 |
| suspension: open days only | 1342 | 2 | 117 |
| suspension: items still out too | 966 | 0 | 131 |
| suspension: over by today not listed | 680 | 1 | 75 |
| suspended: earliest first | 478 | 1 | 78 |
| suspended: equal dates in reverse order of the name | 179 | 0 | 3 |

`rota_handover`:

| Rule: habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| queue: a fixed rotation, whoever is passed over loses the turn | 511 | 2 | 39 |
| days off: only the first day of the turn | 1131 | 1 | 71 |
| days off: the day of the handover at the end not looked at | 745 | 0 | 34 |
| days off: a handover at 00:00 touches the next day | 345 | 0 | 0 |
| days off: ignored in planning | 1380 | 2 | 71 |
| two turns in a row: allowed | 405 | 0 | 13 |
| two turns in a row: also not after a vacant turn | 170 | 0 | 2 |
| nobody can: the front of the queue takes it | 738 | 0 | 19 |
| swaps: days off ignored | 768 | 0 | 37 |
| swaps: the half that is possible is carried out | 718 | 0 | 22 |
| swaps: void if somebody gets two turns in a row | 313 | 0 | 18 |
| swaps: last one first | 293 | 0 | 13 |
| swaps: those of the planned rota | 433 | 0 | 13 |
| swaps: not with a vacant turn | 92 | 0 | 3 |
| covers: the earlier in the list holds | 745 | 0 | 61 |
| covers: the one that starts later holds | 393 | 0 | 41 |
| covers: not over a vacant turn | 363 | 0 | 21 |
| covers: not on a day off | 660 | 0 | 64 |
| stretches: end at every change | 824 | 0 | 40 |
| stretches: vacant ones left out | 711 | 0 | 17 |
| points: from the whole stretch, not the reported part | 1106 | 1 | 195 |
| points: weekend counted once | 2375 | 3 | 154 |
| points: weekend by the start of the stretch | 2008 | 3 | 143 |
| points: weekend from Friday's handover on | 1254 | 2 | 134 |
| points: rounded down | 1620 | 1 | 196 |
| points: rounded once per person | 190 | 0 | 27 |
| points: rounded before the weekend is doubled | 354 | 0 | 79 |
| points: people with 0 left out | 1970 | 0 | 163 |
| points: equal ones by name | 1214 | 0 | 113 |

`grade_book`:

| Rule: habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| excused: counts as 0 | 1167 | 1 | 128 |
| excused: ignored if there are points | 1110 | 0 | 133 |
| missing: left out | 1213 | 2 | 139 |
| missing: 0 before it is due | 790 | 3 | 58 |
| missing: 0 on the due date | 402 | 0 | 7 |
| late: no deduction | 775 | 2 | 169 |
| late: once, not per day | 513 | 1 | 150 |
| late: percent of the points | 456 | 2 | 156 |
| late: down to 0, not to half | 429 | 0 | 131 |
| late: at most half of max | 395 | 0 | 130 |
| drop: none | 1348 | 2 | 118 |
| drop: fewest points instead of lowest share | 562 | 1 | 68 |
| drop: by the points before the deduction | 127 | 0 | 37 |
| drop: equal shares, the lower max first | 525 | 0 | 30 |
| drop: equal marks, the later one first | 276 | 0 | 1 |
| drop: all, if there are few | 1235 | 0 | 98 |
| drop: none, if there are few | 542 | 0 | 40 |
| drop: missing work not dropped | 832 | 2 | 86 |
| drop: excused work uses up a drop | 461 | 1 | 58 |
| result: mean of the shares | 1633 | 1 | 144 |
| bonus: max is counted | 1035 | 1 | 113 |
| bonus: not counted | 875 | 1 | 110 |
| bonus: dropped like a regular mark | 743 | 0 | 64 |
| bonus: enough for a result by itself | 327 | 0 | 22 |
| result: may be above 100 percent | 623 | 0 | 51 |
| total: a category without a result counts as 0 | 1071 | 2 | 74 |
| total: categories count equally | 996 | 2 | 122 |
| total: from the rounded results | 429 | 0 | 50 |
| tenths: rounded down | 1472 | 1 | 168 |
| tenths: half to even | 144 | 0 | 6 |
| grade: from the rounded total | 257 | 0 | 1 |
| grade: limit not included | 293 | 1 | 0 |
| minimum: ignored | 911 | 0 | 46 |
| minimum: one step at most | 102 | 0 | 6 |
| minimum: exactly on it is below | 160 | 1 | 0 |
| minimum: compared with the rounded result | 152 | 0 | 0 |
| minimum: straight to the last grade | 603 | 0 | 25 |

Rules that affect each other: inputs on which both swaps change the answer (for the library, the same loan or the list of
suspensions; for the grade book, the same student):

| Task | Pair | Truth inputs |
|---|---|---|
| `library_loans` | return on a closed day, and grace | 403 |
| | due date moved from a closed day, and the limit for requests | 447 |
| | a renewal that changes nothing, and the number of renewals | 531 |
| | closed days while overdue, and chained suspensions | 385 |
| `rota_handover` | days off, and keeping one's place in the queue | 459 |
| | days off at the handover's date, and void swaps | 394 |
| | vacant turns, and swaps | 91 |
| | merged stretches, and rounding per stretch | 75 |
| `grade_book` | late deduction, and which mark is dropped | 127 |
| | excused work, and the mark that is always kept | 651 |
| | bonus points, and the limit of 100 percent | 528 |
| | categories without a result, and `minimum` | 156 |

## Cold readers (one per task, given only `spec.md`)

| Task | Wrong on truth | Graders | Unsettled inputs they found |
|---|---|---|---|
| `library_loans` | 0 of 3000 | passes both | 1 |
| `rota_handover` | 0 of 3000 | passes both | none |
| `grade_book` | 0 of 3000 | passes both | none, but two unstated input promises |

No answer was wrong, so no fault to assign there. The unsettled input was the spec's fault. What changed after they read:

- `library_loans`: "each member who was suspended at least once" could leave out a suspension that begins after `today`. Now
  "each member with at least one suspension, whether or not it has begun or is over by `today`". The reader had chosen the
  meant reading.
- `library_loans`: the field table now says the periods are in calendar days. The text implied it.
- `grade_book`: the input section now promises that every category, student and assignment named is a listed one, and that
  excused entries have `points` and `submitted` too.
- `grade_book`: "The total is not rounded for this comparison" is removed. It repeated "Rounding happens only where the output
  is described", and saying it for the total only cast doubt on `minimum`, which follows the same rule.

I read the readers' files before running them, and ran them on the final truth inputs.

## Decisions

- No special rule is meant to appear in two tasks. `grace` (library) and the late limit (grade book) both soften lateness, but
  one is a threshold and the other a cap.
- The rota's clocks never change, so there is no daylight saving rule.
- Fractions in the grade book are exact, and the output is in whole tenths of a percent, an exact half rounded up.
- Order: spec, `random_inputs.py`, then the rest. The random generators were not changed afterwards.
- Example outputs come from the two references, which agree. I didn't work them out by hand.

## Deviations

- `ls -R` on `tasks/sensor_rollup` printed the file and model folder names in its `attempts` folder. No content was seen, and
  later commands kept away from it. I also read the specs of the other pilot tasks and `s2b-c-report.md`, as patterns.
- Truth inputs were extended after the first count: `grade_book` got inputs just below a limit (the rounded total decided 6
  inputs, the rounded minimum 0), and `library_loans` got members whose suspensions end on the same day.
- Two swaps were replaced, not just fed with more inputs. "Refused requests use up `max_renewals`" can never change an answer,
  because once a request is refused all later ones are too; it is now "refused requests counted as renewals". Equal dates "in
  order of check-in" decided 10 inputs; it is now "in reverse order of the name", which decides 179. The pair of closed return
  days and grace is now measured with another grace swap (41 before that and the added inputs, 403 after).

## Requests for shared code

None.

## Open questions

1. The random inputs never or hardly ever reach a few rules: handover at exactly 00:00, a total exactly on a grade limit, a
   result exactly on its `minimum` or rounded up to it. That is by design, and it is where the edge generator should differ.
2. Should a fresh reader see the final wording of `library_loans` and `grade_book`? I think not: no answer changed.

## Blocked

Nothing.
