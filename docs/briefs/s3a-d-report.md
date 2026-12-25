# Report s3a-d: the tasks `bus_timetable`, `field_parser` and `rating_update`

## For the user

- Three new tasks are ready: a bus stop's departure board, a parser for a small settings file, and player ratings updated
  period by period. Each has about ten rules of different kinds.
- Both references agree on all 3,000 truth inputs per task. Every rule tested decides at least 75 of them; 60 were asked for.
- **All three cold readers got everything right** from the spec alone, at the first try. So the specs are clear, but this
  says nothing about whether the tasks are hard enough for the study's model.
- After its reader was done I added one limit to the `field_parser` input: no line ends in two backslashes. No fresh
  reader has seen that sentence.
- Nothing was downloaded, no paid API call was made, nothing is committed.

## Files

`tasks/<task>/` for each of the three, with `spec.md`, `random_inputs.py`, `examples.json`, `check.py`, `truth/inputs.py`,
`truth/second_reference.py` and one solution in `correct/tuning/`. Plus `tests/test_<task>.py`, `docs/kinds/<task>.md` and
this report. Nothing shared was changed.

## Results

Tests: 155 passed in 51 s (the three new files and `tests/test_tasks.py`). The other test files were not run.
`python -m convgate <task>` takes 7 s, 3 s and 6 s; each right solution is right on truth and passes both graders. The
specs have 81, 95 and 102 lines, the right solutions 55, 94 and 76.

How many truth inputs each rule decides: the inputs whose answer changes when that rule is swapped for the habit named
(printed by the task's test with `-rP`). The last two columns are the graders' own inputs, from a throwaway script.

`bus_timetable`:

| Rule: habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| service day: yesterday's trips after midnight forgotten | 691 | 1 | 21 |
| service day: tomorrow's trips forgotten | 75 | 0 | 6 |
| service day: `day` is the date on the clock | 1019 | 1 | 25 |
| updates: matched to the date on the clock | 671 | 1 | 11 |
| period: last day out | 506 | 0 | 0 |
| period: first day out | 673 | 0 | 0 |
| holiday: an ordinary weekday | 115 | 1 | 8 |
| holiday: nothing runs | 387 | 1 | 17 |
| exception: only within the period | 180 | 0 | 0 |
| exception: a holiday goes first | 176 | 0 | 1 |
| last: out | 554 | 1 | 1 |
| last: always a departure | 470 | 0 | 38 |
| early: expected before its planned time | 253 | 0 | 10 |
| board: a departure at now is on it | 996 | 0 | 13 |
| board: one at the end is not | 565 | 0 | 4 |
| board: chosen by planned time | 685 | 1 | 27 |
| order: by expected time | 461 | 1 | 25 |
| order: trip before line | 330 | 0 | 8 |
| per line: cancelled ones use it up | 301 | 0 | 9 |
| per line: counted for the whole board | 638 | 1 | 77 |
| cancelled: left out | 497 | 1 | 16 |

`field_parser`:

| Rule: habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| joined lines: a comment is never continued | 297 | 0 | 0 |
| joined lines: spaces of the next line kept | 136 | 0 | 0 |
| line numbers: of the last joined line | 322 | 0 | 9 |
| line numbers: after joining | 322 | 1 | 13 |
| comment: any # outside quotes | 1068 | 0 | 0 |
| comment: only at the start of a line | 1487 | 1 | 99 |
| comment: # in quotes too | 553 | 0 | 0 |
| quotes: commas in them separate | 850 | 1 | 183 |
| quotes: spaces in them removed | 902 | 0 | 0 |
| quotes: doubled ones stay double | 701 | 1 | 0 |
| quotes: allowed inside a plain item | 339 | 0 | 9 |
| empty items: kept | 1007 | 0 | 19 |
| empty items: quoted ones left out too | 419 | 0 | 0 |
| keys: case-sensitive | 1363 | 1 | 107 |
| sections: not case-sensitive | 487 | 0 | 52 |
| sections: a repeated header starts afresh | 441 | 1 | 50 |
| sections: empty ones listed | 835 | 1 | 69 |
| sections: ordered by their first key | 104 | 0 | 5 |
| =: the key keeps its place | 353 | 1 | 64 |
| =: the first one wins | 857 | 2 | 112 |
| =: no items changes nothing | 631 | 0 | 41 |
| =: no items keeps an empty key | 1231 | 1 | 106 |
| +=: the key moves to the end | 322 | 0 | 24 |
| +=: an error for a new key | 1974 | 0 | 143 |
| errors: a bad header ends the section | 497 | 0 | 0 |
| errors: the good items are kept | 492 | 0 | 7 |

`rating_update`:

| Rule: habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|
| ratings: updated after every game | 1377 | 3 | 151 |
| difference: no limit of 400 | 577 | 1 | 145 |
| difference: limited in one direction only | 569 | 1 | 145 |
| rounding: per game | 856 | 0 | 120 |
| rounding: half to even | 257 | 0 | 5 |
| rounding: half up | 308 | 1 | 12 |
| factor: a top player by the present rating | 632 | 1 | 47 |
| factor: exactly top is not a top player | 503 | 0 | 1 |
| factor: new goes before top | 693 | 0 | 51 |
| factor: still new at exactly new_until | 682 | 1 | 34 |
| factor: with the games of the period added | 720 | 1 | 51 |
| opponents without a rating: added to games | 1436 | 2 | 156 |
| pair limit: none | 973 | 1 | 96 |
| pair limit: forfeits use it up | 349 | 0 | 31 |
| pair limit: over all periods | 1369 | 1 | 125 |
| forfeits: rated | 1470 | 1 | 127 |
| forfeits: nobody takes part | 138 | 0 | 6 |
| forfeits: both take part | 138 | 0 | 5 |
| taking part: only against an opponent with a rating | 349 | 0 | 23 |
| first rating: only games of one period | 806 | 2 | 94 |
| first rating: more than min_games needed | 650 | 1 | 62 |
| first rating: rounded to the nearest | 254 | 0 | 49 |
| first rating: games start at 0 | 885 | 1 | 118 |
| breaks: decay from period `grace` on | 1097 | 1 | 72 |
| breaks: decay once per break | 260 | 1 | 10 |
| breaks: not in a row | 458 | 0 | 39 |
| breaks: no floor | 384 | 0 | 9 |
| breaks: a rating below the floor is lifted | 310 | 0 | 8 |
| peak: never raised | 1642 | 1 | 116 |
| order: most games first | 418 | 0 | 7 |
| order: games ignored | 274 | 0 | 4 |

Cases where two rules meet, and how many truth inputs hold one (tested, at least 60 each):

| Case | Truth inputs |
|---|---|
| a departure of yesterday's service day after midnight has an update | 381 |
| a late departure is listed before one expected sooner | 157 |
| a holiday and an exception on the same day | 580 |
| a comment swallows the next line | 421 |
| an error on a line after a joined one | 322 |
| a value that is only a comment removes its key | 475 |
| a player with a fresh rating plays rated games | 575 |
| a player is both new and a top player | 709 |
| the pair limit keeps a player from a first rating | 84 |

## Cold readers (one per task, given only `spec.md`)

| Task | Wrong on truth | Unsettled inputs they found |
|---|---|---|
| `bus_timetable` | 0 of 3000 | none |
| `field_parser` | 0 of 3000 | none |
| `rating_update` | 0 of 3000 | none |

There was no disagreement to settle and no fault to assign. They listed 5, 4 and 7 sentences they had to think about, chose the
meant reading each time and said the text settles it. One remark changed a spec: in `field_parser`, a line that ends in two
backslashes followed by an empty line was "settled, but easy to miss". That is an accident of joining and not a rule worth
testing, so the input section now rules it out. The readers' code was read before it was run on this PC.

## Decisions

- Kinds of rule, spread over the tasks: calendars, ends of ranges and what goes first (`bus_timetable`); order of steps,
  empty values and order of keys (`field_parser`); rounding, counting and state carried between periods (`rating_update`).
- `rating_update` uses a straight-line expected score with a limit of 400, so all answers are exact integers.
- `peak` and `games` are in the output of `rating_update`, and `day` in that of `bus_timetable`, so that slips show.
- Truth inputs were changed after the first test run: two rules decided only 38 and 36 inputs, and one generator could make a
  negative `games`. The random generators were written right after the specs and never changed.
- A habit that turned out to equal another one ("only rated games count as taking part") was replaced in the tests.
- Several rules are hit by none of the 200 random inputs (see the tables). That is left as it is: the generator isn't tuned.

## Deviations

- The cold readers worked before the references existed, and before the sentence on two backslashes was added.
- One helper file with test code was written to the shell's `/tmp` instead of the scratch folder, and deleted in the same command.
- The kinds were listed after the tests, not before. They come from the spec, but I knew my own list of habits.

## Requests for shared code

None. `convgate/pilot.py` names its tasks itself, as noted in s2b-c.

## Open questions

1. All three readers were strong general models and made no mistake. Only attempts by the study's model can show whether
   these tasks yield enough mistakes.

## Blocked

Nothing.
