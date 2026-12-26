# utc_days: report

**Rounds used:** 1 of 3. Done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right
solutions pass on all 40 at every size.

## Bugs that still get past (of 40 seeds)

| bug | targeted, 5 inputs | hardened, 5 | both graders, 20 | both graders, 200 |
|---|---|---|---|---|
| day_total, local_day, range_ends | 0 | 0 | 0 | 0 |
| negative_minutes | 1 | 3 | 0 | 0 |
| offset_minutes | 0 | 2 | 0 | 0 |

## Properties

In `check`:
- Shape: `[YYYY-MM-DD, integer]` pairs. Kind 1.
- Length: one pair per day of the range. Kind 1.
- Order: days strictly rising. Kind 1.
- Bounds: days between first_day and last_day. Kind 1.
- Bounds: each total between the sum of the negative and the sum of the positive values. Skipped without events. Kind 1.
- The totals add up to the values of the events in the range. Used only if every event's written date is more than a day inside or
  outside the range as described in the code, so that no offset has to be worked out. Kind 2.

With a changed input, all kind 3 (usually 4 changes per generated input):
- `rewritten`: the same minutes added to local time and offset, events shuffled. No effect.
- `added`: events with offset zero in the first or last second of a day, in and next to the range. Their value goes to the
  day written in them, or nowhere.
- `range`: another first_day and last_day, often wide enough for the conserved total. Days in both ranges keep their total.
- `moved`: events and range moved by the same number of days. The same totals in the same order.
- `times n`: values multiplied and usually every event listed twice. Every total is multiplied.

## For the reviewer

- Length, order and bounds of the days are each on the allowed list, but together they leave only one possible list of days.
- For a one-day range with every event far outside it, the conserved total leaves only 0 for that day.
- `added` reads the day from the text of an event with offset zero. The spec states that effect directly; events with other
  offsets are never placed on a day.

## What no allowed property could catch

Nothing in set A. In general, a mistake that shows only at one particular date or offset is caught only if an input happens
to hit it.

## Deviations

None from the brief. `scratch/look.py` checks that generated and changed inputs are allowed (6000 seeds, all were) and that
`changes` leaves `data` as it is. No wrong solution was written, and set A was run only by the tool.

## Outside this folder

Nothing was opened, listed or searched outside this folder; only the Python named in the brief was run. The project's and the user's
CLAUDE.md files were in my context from the start. They describe the study in general (sets B and C exist, the names of
other folders) and show no solutions or truth inputs.
