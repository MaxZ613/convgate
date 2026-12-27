# daily_z

Rounds used: 1 of 3. Done: at 200 inputs no bug of set A passes on any of 40 seeds, for both graders, and both right
solutions pass on all 40.

## Bugs that still get past (of 40 seeds)

| | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| flat_baseline | 0 | 0 | 2 | 0 |
| the other six | 0 | 0 | 0 | 0 |

## Properties

`check`, all kind 1:
- one entry per day; each entry null or a finite number
- at most (number of events - 2) numbers, as a number needs its own event and two earlier totals

`changes` and `compare`, all kind 3. Each generated input gets up to five changes, in this order:
- `same`: totals scaled and shifted (every t becomes k*t + c), events shuffled, split, moved within their UTC day, written with
  other offsets, all dates moved, more output days. Entries stay, or turn their sign if k < 0.
- `rearranged`: for one day, its baseline totals change places within the lookback days, and events outside them are added.
  Sometimes three totals are mirrored about their mean, which conserves sum and sum of squares. That day's entry stays.
- `doubled`: every day becomes two equal days and lookback doubles. Null stays null, a number moves away from 0, by the
  factor sqrt((2n-1)/(2n-2)) for n baseline totals.
- `touched`: one day's total is raised, a later day loses its events. Entries that depend on neither stay; the emptied day is
  null; the raised day stays null or stays a number, and a number moves in the direction of the raise.
- `steps`: a day and its lookback days are there twice, its own total raised by one step and by two. The entry rises in
  equal steps.

For the reviewer: the factor in `doubled` uses n, counted from the input, so it is the property closest to the line. It
relates two outputs and doesn't give the value of either. The plain "moves away from 0" is a separate statement above it
and stands without it. In `touched`, "the emptied day is null" fixes one entry, as the effect of the change that the spec states.

## What no allowed property could catch

- Nothing in set A.
- By reasoning only, not tried: a mistake that multiplies every number by the same constant passes all of these properties,
  as they compare outputs with each other. The targeted grader would see it.

## Deviations and other notes

- Besides the tool, I ran the two right solutions with a throwaway script, `scratch/t.py`, on 6000 inputs each from my
  generator, the plain random one and a third with extreme sizes and dates. No property rejected them, and all changed
  inputs were allowed. That script also used `check.py`, only to confirm the right solutions' outputs; the two files don't.
- No wrong solution was written, and set A was run only in the round.
- `doubled` is left out if lookback is above 30 or a window has more than 50 events, as the result would not be allowed.
- Seen from outside this folder: I opened nothing, but the project's `CLAUDE.md` was in my context from the start. It
  describes the experiment's rules and folders, and no bug or solution.
