# click_sessions

Rounds used: 1 of 3. Done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right solutions pass on all 40.

## Bugs that still get past (seeds of 40)

| Bug | targeted, 20 | hardened, 20 | targeted, 50 | hardened, 50 | both, 200 |
|---|---|---|---|---|---|
| removed_clicks | 3 | 4 | 1 | 1 | 0 |
| repeat_compared_with | 7 | 12 | 0 | 2 | 0 |
| the other five | 0 | 0 | 0 | 0 | 0 |

At 5 inputs (usually one generated input and four changes) these two pass on 19 to 24 seeds, the others on 0 to 6.

## Properties

Kind 1, in `check`: keys and types; order by start and user; sessions of a user don't overlap; user occurs in the input; length from 0 to
`max_length`; start at a click, end at a click or leave; one click and a later end only with a leave; bounds on `clicks`; source is one of a
click in that time; who clicked signed in has a session; bounds on `left_out`; `average` null or a number as the session list requires,
and between the shortest and longest length.
Kind 2: clicks in sessions plus `left_out` are at most the number of events.
Kind 3, in `changes` and `compare`:
- `retold`: other list order, equal times spread out in listed order, times and limits multiplied (limits up to the last value that
  divides the same), users given or left away where the owner is the same, signed events moved to other devices. Same sessions.
- `noise`: repeated clicks, pings and leaves with no open session. Same answer.
- `callers`: new users with one-click sessions. Exactly those are added, the average stays, `left_out` grows by 1.
- `guests`: new users with several clicks, one per rule. Exactly those sessions are added, the average moves towards their lengths.
- `scaled`: all times and limits multiplied. Same sessions, average multiplied but for rounding, a half rounded up.

## For the reviewer: closest to the line

- `callers` and `guests` hold small scripted users with known sessions. I count them as added items whose whole effect the spec states.
  They are the strongest part, and each user is one row that can be struck alone.
- The bounds on `average` leave one value if all lengths are equal. That it is null without a session of two clicks is taken as a fact about
  the output's shape. These are three separate checks.
- `_noise` looks at whether a click's page differs from the one before, to place a repeat safely. It only builds the input.

## What no allowed property could catch

Nothing in set A. Not covered: a wrong average that stays within its bounds, scales like a right one and ignores one-click sessions, since
working out the mean is not allowed.

## Deviations

None from the rules. Besides the tool, I ran a right solution in a throwaway script (`scratch/stats.py`) on my own inputs and on ones with
extreme limits, to check that the properties hold. No wrong solution was written, or run outside the round.
`retold` multiplies nothing when limits or times are too large (24 of 750 generated inputs), and `scaled` is then left out.

Seen outside this folder: no file was opened, listed or searched. A traceback showed the path of Python's own `random.py` and one line of it.
