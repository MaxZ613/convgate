# Report: daily_z

Rounds used: 1 of 3. Both right solutions pass both graders on 40 of 40 seeds at 5, 20, 50 and 200 inputs. A rereading of
the spec before the round found nothing more to change. No wrong solution was written or run, so how much the
grader catches is untested here.

A scratch run (`scratch/stress.py`) also tried both right solutions on 1500 targeted, 1500 plain random and 4000 extreme
inputs (years 2000 and 2099, 100 events, lookback up to 60): no false rejection, and every changed input was allowed.

## Properties

`check`
- Kind 1: a list with one entry per day; each entry null or a finite number.
- Kind 1: at most (events - 2) entries are numbers. A bound.

`changes` and `compare` (up to 4 changes per input, so 5 inputs are one generated input and its changes)
- `rewritten`, kind 3: other offsets for the same UTC times, new order, events split, all dates moved, events added that no
  entry depends on, the same amount added to every day that has events, all values multiplied. Entries stay, or change sign
  if the factor is negative.
- `alone`, kind 3: some days, each kept with only its own baseline, with a longer lookback that adds only days with no
  events. Entries stay.
- `alone`, kind 3: one day three times, with 0, a and 2a added to its total. Two equal steps, not downwards.
- `doubled`, kind 3: each baseline total occurs twice as often. Null stays null; the score grows by a factor between
  sqrt(1 + 1/(2*lookback - 2)) and sqrt(1.5).
- `nulled`, kind 3: one day gets a baseline of equal totals or of one total, another loses its events. Both are null, and
  entries that have no changed day in reach stay.

For the reviewer: at lookback 2 the two bounds of `doubled` meet, because the baseline then has exactly 2 totals. It is a
relation between two outputs, not a value worked out from the input.

## What no property here catches

- A wrong constant factor on every score. The changes only relate scores to each other.
- A centre other than the mean that moves and scales the same way, such as the median, and likewise another measure of
  spread that scales the same way, unless `doubled` shows it. The targeted grader does see these.
- Dividing by n instead of n - 1 when lookback is over 30: `doubled` would need a lookback over 60, so it is left out there.
  At 30 or less it applies whenever the events fit within 100.

## Deviations

None. Nothing outside this folder was opened, listed or searched, apart from running the named Python. `convgate/harden.py`,
`convgate/measure.py` and `tasks/daily_z/check.py` were read, all inside the folder; nothing was imported or copied from them
into the two files.
