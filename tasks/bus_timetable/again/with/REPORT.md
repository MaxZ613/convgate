# bus_timetable

**Rounds used:** 1 of 3. Done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders. Both right
solutions pass on all 40 seeds at every size.

## Bugs that still get past (of 40 seeds)

| Bug | targeted, 20 | hardened, 20 | either, 200 |
|---|---|---|---|
| holiday_weekday | 8 | 13 | 0 |
| night_trips_lost | 3 | 6 | 0 |
| cancelled_counted | 0 | 3 | 0 |
| the other four | 0 | 0 | 0 |

At 50 inputs only holiday_weekday still gets past, on 1 seed, hardened grader.

## Properties

On one output (`check`):
- Kind 1: list, keys, types, formats; the trip exists and the entry has its line number.
- Kind 1, bounds: expected time (planned if cancelled) inside the window; planned time between `first` and `last`.
- Kind 1: a delay or cancellation shown is one that some update of that trip has (one way only).
- Kind 1: one delay per trip and service day; departures of a trip and service day are a multiple of `every` apart.
- Kind 1: strict board order, so no repeats; at most `per_line` not cancelled per line.

On changed inputs (3 per generated input), all kind 3:
- `same board`: rewrites with no effect. Holiday swapped for a weekday treated like Sunday, or the reverse; weekdays and
  period changed where an exception decides or the day can't reach the board; early updates changed, added or removed;
  updates and exceptions on far days; `last` moved without gaining or losing a departure; lists shuffled; all days moved by whole weeks.
- `other window`: other `now`, `within`, `per_line`. Departures in both windows are on both boards, except those that
  the limit per line may have cut.
- `other trips`: new updates, trips moved or one interval longer, one calendar stopped for a day by an exception. Each
  departure moves as stated, with the same allowance for the limit.

A reviewer may want to look closest at `_carried` (it applies a changed delay to a departure seen on the other board) and
at the bounds `first` to `last`, which meet when a trip has `first` equal to `last`.

## What no allowed property could catch

- Nothing in set A.
- By reasoning only: a mistake that alters both boards of a pair in the same way and leaves each board plausible. An
  example is a departure missing from both. Working out which departures must be there is not allowed.

## Checks and deviations

- A scratch script (`scratch/stress.py`) tried both right solutions on 4000 allowed inputs, including empty lists, full
  lists and the first and last years: no rejection, no changed input that isn't allowed, `data` never altered.
- That script ran the right solutions directly, in its own process, not through the tool. Set A ran only in the round.
- Its first run looped forever because of a mistake in the script (too few trip and day pairs) and was stopped after
  over 6 minutes. The two files of the grader were not involved.
- I read `check.py`, `harden.py` and the rest of the tool, but copied nothing from them.
- Neither file was changed after the round.

**Outside this folder:** I opened, listed and searched nothing there. The session itself had already shown me the
project's CLAUDE.md, with its rules and layout, but no solutions, set B, set C or truth inputs.
