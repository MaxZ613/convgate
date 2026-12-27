# bus_timetable: report

**Rounds used: 1 of 3.** At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right
solutions pass on all 40 at every size. The files were not changed after the round.

Seeds (of 40) on which a bug still gets past:

| Bug | targeted, 20 | hardened, 20 | targeted, 200 | hardened, 200 |
|---|---|---|---|---|
| cancelled_counted | 3 | 12 | 0 | 0 |
| exception_too_weak | 13 | 18 | 0 | 0 |
| holiday_weekday | 1 | 3 | 0 | 0 |
| last_departure | 0 | 2 | 0 | 0 |
| limit_scope | 1 | 1 | 0 | 0 |
| night_trips_lost | 0 | 11 | 0 | 0 |
| order_by_expected | 3 | 3 | 0 | 0 |

At 50 inputs the hardened grader still misses cancelled_counted (1), exception_too_weak (4) and night_trips_lost (2).

## Properties (none of kind 2)

Kind 1, in `check`: keys, types and clock form; line and trip occur together in the input; at most `within` after `now`;
lateness 0 to 600; late or cancelled only with an update; one delay per trip and day; service time between `first` and
`last`; shown departures of a trip and day are `every` apart; at most `per_line` per line; strict board order.

Kind 3, two changed inputs per generated one:

- **same board** (no effect; days move with `now`): each step below is used with chance 0.8, the last two always.
  Holiday swapped for a weekday treated like Sunday, or the reverse; weekdays that decide nothing toggled; period cut to
  the days needed, or extended over days with an exception; `last` moved within its slack; early updates changed, dropped or
  added; updates and exceptions for other days and calendars; a trip whose calendar does not run; whole weeks; list order.
- **other board** (stated effect): moved window, new `per_line`, changed delays or cancellations, an exception that stops a
  calendar on one day, first departure dropped. A departure in the time of both boards must be on both, unless its line is
  full there.

## Checked

Both files also ran on 6,000 targeted and 6,000 plain random inputs with one right solution (`scratch/stats.py`): no false
alarm, no input that isn't allowed, and `data` was left as it was.

## Points for the reviewer

- "every apart" and "line and trip together" are facts about the output, but the closest of kind 1 to the spec's rules.
- "same board" uses that only the service days yesterday, today and (if the board passes midnight) tomorrow can matter. This
  follows from 29:59 and a delay of at most 600.
- "other board" compares a changed delay with the new update's value, as the effect of the change.

## What no allowed property could catch

Nothing in set A. By reasoning only, not tried: a mistake that treats an input and both its changes alike stays unseen, such as
a weekday taken from the wrong day in a way that all the changes keep.

## Deviations

Two small text files with diffs were written to `/tmp` instead of `scratch`, and deleted. Nothing else.

## Outside this folder

Apart from those two files and the named Python, I opened, listed and searched nothing outside. The project's CLAUDE.md
was in my context from the start; it describes the study in general and shows no hidden solutions or inputs.
