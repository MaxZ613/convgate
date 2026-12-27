# daily_z

Rounds used: 1 of 3. The rereading after round 1 found nothing to change, so the files of round 1 count.
Both right solutions pass both graders on 40 of 40 seeds at 5, 20, 50 and 200 inputs.

## Properties

In `check`:
- Kind 1: a list with one entry per day; each entry is null or a finite number.
- Kind 1 (bound): at most `events - 2` entries are numbers.

In `changes` / `compare` (each input gets `replay` and `same`; where no `replay` fits, `twins` and/or `swap`, and `same`):
- `replay`: one day's baseline is laid out again several times, `lookback + 1` days apart, its totals on other days of
  the window and all moved by one constant. The day after each copy is scored.
  - Kind 2: the baseline's own n totals, scored in turn, have scores that add up to 0 and squares that add up to n - 1,
    and none is null.
  - Kind 3: the original total keeps its entry.
  - Kind 3: the entry becomes null when the day loses its events, when its baseline keeps at most one total, and when
    the baseline's totals are made equal.
- `twins` (kind 3): lookback doubled and each baseline total copied; the entry is scaled by sqrt((2n-1)/(2n-2)).
- `swap` (kind 3): the earliest day of a window and a later day in it exchange events; days whose baseline holds both or
  neither keep their entry.
- `same` (kind 3): order, offsets, time within the UTC day, splitting an event, moving all dates, moving `first_day` or
  `last_day`, events out of reach, a factor, a constant on every total. Entries stay, except for the sign.

## For the reviewer to judge

- The replay sums (kind 2) and the twins factor (kind 3) follow from the formula's mean and n - 1; the spec does not state
  them in words. Neither gives the value of any single entry from the input.
- `properties.py` works out UTC day totals to choose and describe a change. It never works out a mean, a standard
  deviation or an entry.
- The three null cases pin an entry to null, but only as the stated effect of a change.

## What the properties can't catch, or only partly

- Null rules are not checked on an input by itself, since that would follow the spec's rule for a field.
- `replay` needs 3 or more unequal totals, at most 100 events and (n - 1)(lookback + 1) + 1 <= 100 days. `twins` needs
  lookback <= 30. So a wrong denominator that shows only for lookbacks above 30 with many totals can be missed.
- A mistake that treats an input and its changed form alike, on an input where neither `replay` nor `twins` fits, passes.
- `-00:00` is allowed by `valid.py`; I tried it on the right solutions, but the generated inputs don't use it.

## Checks and deviations

- `scratch/stress.py` ran the right solutions on 6000 inputs each from my generator, the plain one and one with extreme
  allowed inputs (years 2000 and 2099, 100 events, lookback 60). All changed inputs were allowed, `data` stayed as it was,
  and no right solution was rejected.
- I did not open `check.py`. I read `harden.py`, `measure.py`, `task.py` and part of `runner.py`.
- No wrong solutions were written or run. There were none in the folder, so the round says nothing about catching power.
- Outside this folder: I opened nothing. The session itself showed me the repository's `CLAUDE.md` (the experiment's
  rules and commands) at the start; it holds no solutions or truth inputs.
