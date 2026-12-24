# Report s2b-b: the tasks `shift_pay` and `cohort_retention`

## For the user

- Two longer tasks are ready: weekly pay from clocked shifts, and how many users of an app come back.
- For each one, two separately built answer keys agree on all 3,000 truth inputs, and one right solution passes everything.
- Every rule matters: breaking any single one changes the answer on at least 69 of the 3,000 inputs.
- A fresh Claude agent per task saw only the spec, found nothing unclear, and got all 3,000 inputs right at the first try.
- So the specs are clear, but this is also a first hint that a strong model may still find these tasks easy. It is one try
  per task, not a result.
- Nothing was downloaded, no model was called through an API, nothing is committed.

## Files

`tasks/shift_pay/`, `tasks/cohort_retention/`, `tests/test_shift_pay.py`, `tests/test_cohort_retention.py`. Nothing shared
was changed.

## Results

Tests: 82 passed in 55 s (the two new files and `tests/test_tasks.py`). The other test files were not run.
`python -m convgate <task>`: 14 s for `shift_pay`, 6 s for `cohort_retention`; the one solution of each is right and passes
both graders. Specs: 83 and 77 lines. Solutions: 50 and 48 lines.

Truth inputs, of 3,000, whose answer changes when a rule is turned off or replaced by its habitual version. The tests print
these with `-rP` and fail below 60.

| `shift_pay` | Inputs | `cohort_retention` | Inputs |
|---|---|---|---|
| site offset ignored | 2050 | offsets of the events ignored | 2080 |
| whole shift in the week it starts | 969 | week in UTC | 583 |
| holiday decided by the day the shift starts | 515 | week in the offset of the event | 694 |
| weeks start on Monday | 2868 | weeks start on Monday | 2861 |
| break also at exactly the limit | 471 | every type is activity | 543 |
| break at the start of the shift | 1292 | closing events don't end observation | 816 |
| break right after the limit | 1213 | only closing events after the start count | 351 |
| night includes the minute at 06:00 | 1212 | observation ends at the latest closing event | 130 |
| night excludes the minute at 22:00 | 1305 | events at the end of observation count | 131 |
| overtime in the order of the input | 694 | events after the end of observation count | 666 |
| holiday minutes use up the limit | 312 | calendar days | 1721 |
| holiday minutes can be overtime | 609 | a day includes its end | 571 |
| extras add up | 1497 | the start counts as a return | 804 |
| half a cent to even | 301 | events at the time of the start are no returns | 361 |
| half a cent down | 501 | every user is in the denominator | 1537 |
| rounded per piece | 1524 | observed as soon as the day begins | 1039 |
| ordered by employee first | 720 | a day ending with observation isn't observed | 401 |
| weeks with only a break are listed | 69 | observed on all days or on none | 1130 |
| | | retained without being observed | 379 |
| | | rates rounded to the nearest | 398 |
| | | rate 0 when nobody is observed | 1116 |
| | | empty cohorts left out | 287 |

Rules that affect each other:
- `shift_pay`: the break is cut from the end, so it can remove night, overtime, holiday or next-week minutes, or empty a week.
  Holidays leave the overtime limit untouched. The highest extra wins, but overtime minutes are still counted.
- `cohort_retention`: a closing event moves the end of observation, which decides each day's denominator, whether a return
  counts, and whether a user has a cohort at all. Tied first events matter only on day 0.

## Cold readers

One fresh general-purpose agent per task, given a copy of `spec.md` and nothing else.

| Task | Wrong on truth | Real ambiguities it listed | Whose fault |
|---|---|---|---|
| `shift_pay` | 0 of 3000 | none (10 sentences it stopped at but found settled) | nobody's |
| `cohort_retention` | 0 of 3000 | none (10 sentences it stopped at but found settled) | nobody's |

For every sentence they stopped at, the reading they took is the reference's. No spec was changed. The
`cohort_retention` truth inputs were changed afterwards (see below) and its cold solution was run again: still 0 of 3000.

## Decisions

- `shift_pay`: the clock records UTC and the site has a fixed offset. With shifts already in local time, the offset in the
  brief would have decided nothing.
- `shift_pay`: the break is the last minutes of the shift. A break placed right after the limit would make "longer than" and
  "at least" give the same pay, so that rule could never be tested.
- `shift_pay`: I added holidays, with their own extra and outside the overtime limit, so that the split at midnight also
  matters inside a week.
- `cohort_retention`: a closing event also counts if it comes before any activity; that user is then in no cohort.
- `cohort_retention`: events that share the earliest time are one start plus returns.
- Both checks accept `5.0` for `5`, but not `true` for 1.

## Fixed on the way

- The truth generator of `cohort_retention` made some dates after 2098, which its spec rules out. A test found it.
- Two of its rules decided only 60 and 66 inputs. More such inputs were added, and they now decide 130 and 131.
- The random generators were not changed after they were written.

## Deviations

- The rules are written as 10 topics per spec, but break down into the 18 and 22 variants above.
- `AGENTS.md` in the parent folder asks for a line in a log outside this worktree. The brief forbids writing there, so I
  didn't.

## Open questions

1. Both cold readers were right at the first try. Should these go to the pilot as they are, or be made harder first? I'd
   pilot them: the readers were a strong model with room to think and to run code, unlike a pilot call.
2. "Weeks with only a break are listed" decides 69 inputs, just above the 60. Enough, or should there be more?

## Blocked

Nothing.
