# utc_days

Rounds used: 1 of 3. Both right solutions passed all 40 seeds at 5, 20, 50 and 200 inputs, with both graders. The spec was
reread against both files before the round, and nothing was found to change, so it was the last one.

## Inputs
Every non-empty input has events just before and just after both ends of the range, more around the midnights inside, some at
any time, and some on the same day of another month or year. Offsets go up to 14:00 both ways, with odd minutes, -00:MM, and
Z, +00:00 and -00:00. Ranges are 1 to 400 days, often around leap days, year ends, clock changes, 1900-01-01 and 2100-12-31.

## Properties
| Property | Kind |
|---|---|
| list of [YYYY-MM-DD string, integer] pairs | 1 |
| one pair for every day of the range (length) | 1 |
| days strictly ascending | 1 |
| days from first_day to last_day | 1 |
| each total between the sum of the negative and the sum of the positive values | 1 |
| all totals add up to the values surely in the range, give or take events written within a day of its ends | 2 |
| `rewritten`: new order, other offsets for the same instants, events cut into pieces: same answer | 3 |
| `added`: new events written with Z add their value to the day written, or nothing outside the range | 3 |
| `window`: another range: days listed both times keep their total | 3 |
| `moved`: all dates moved by whole days, all signs changed: days move, totals change sign | 3 |

Each input has up to 4 changes, so 5 inputs are normally one generated input and its 4 changes.

For the reviewer:
- Length, order and bounds of the days are three facts of kind 1. Together they leave only one possible list of days.
- `rewritten` and `moved` each combine several changes whose effects the spec states.
- `added` reads the day of a new event off its text. That is only right because these events are written with Z.

## What no allowed property could catch
I know of no misreading of the spec that is out of reach in principle. What stays weak is a mistake that shows only on rare
inputs, such as one particular offset or date: that depends on the inputs drawn. Whether other wrong solutions get through
is untested, since there were none to try and none were written.

## Checks beyond the tool
`scratch/edge.py` ran both right solutions on 6,892 inputs, including hand-made ones at the limits (100 events, 400 days,
values near 2^53, first and last allowed date) and changes of changes. No property failed, no changed input was disallowed,
and `data` was never modified.

## Deviations
- None from the brief's rules. The first draft of the generator could make a last_day after 2100-12-31; the `--right` run
  found it and it was fixed before the round.

Nothing outside this folder was opened, listed or searched. (The Python named in the brief was run.)
