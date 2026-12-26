# utc_days: report

Rounds used: 1 of 3. The tool counts the task as done; both files are unchanged since that round.

## Bugs of set A that still get past (of 40 seeds)

| Grader | 5 inputs | 20 inputs | 200 inputs |
|---|---|---|---|
| targeted | negative_minutes 4, offset_minutes 2 | none | none |
| hardened | negative_minutes 6, offset_minutes 4, local_day 1 | none | none |

Both right solutions pass on all 40 seeds at every size, for both graders.

## Properties

In `check`:
- Kind 1, shape: list of [string, integer] pairs, days written YYYY-MM-DD.
- Kind 1, length: one pair per calendar day of the range.
- Kind 1, bounds: listed days are real days from first_day to last_day.
- Kind 1, order: days strictly increasing, so no repeats.
- Kind 1, bounds: positive totals add up to at most all positive values; the same for negative ones. Left out if all values are 0
  or there are none, where it would pin the totals.
- Kind 2: if every event is written at least a day inside both ends, the totals add up to the values.

In `changes` and `compare` (each input gets the first two and two of the other three, where they fit):
- Kind 3, "same moments": every event rewritten with another offset, in a new order. No effect.
- Kind 3, "events at the ends": one event with Z on a listed day adds its value there; events with Z on the days just outside
  the range have no effect.
- Kind 3, "other dates, values negated": all dates moved by the same number of days, values negated. Totals are negated.
- Kind 3, "other range": either end moved by up to 2 days. Days in both ranges keep their totals.
- Kind 3, "split events": events given as two at the same time with the same sum. No effect.

## For the reviewer

- Length, bounds and order are separate kind 1 facts, but together they leave only one possible list of days. No single one does.
- "Same moments" parses the old offset in order to write the new one. It never works out which day an event falls on.

## What no allowed property could catch

Nothing in set A.

## Deviations

None from the brief. `scratch/edges.py` runs only the two right solutions, on extreme inputs and 1000 generated ones: all changed
inputs were allowed, `data` stayed as it was, and nothing was rejected. No wrong solutions were written, and set A ran only in the round.

## Outside this folder

I opened, listed and searched nothing outside this folder. My session's starting context did include, without my asking, the
repository's CLAUDE.md (project overview and experiment rules) and the user's global one. Neither shows other bugs, truth
inputs or other graders.
