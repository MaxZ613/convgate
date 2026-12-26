# room_bookings

Rounds used: 1 of 3. At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders; both right solutions pass on
40 of 40. Nothing was changed after the round.

## Bugs that still get past (seeds of 40)

| bug | targeted 20 | hardened 20 | targeted 200 | hardened 200 |
|---|---|---|---|---|
| claim_order | 10 | 16 | 0 | 0 |
| past_midnight | 8 | 8 | 0 | 0 |
| skip_against_move | 0 | 0 | 0 | 0 |
| stop_after_move | 4 | 16 | 0 | 0 |
| stop_day | 0 | 0 | 0 | 0 |
| stray_move | 0 | 0 | 0 | 0 |
| week_anchor | 0 | 2 | 0 | 0 |

At 50 inputs, past_midnight still passes on 1 seed for each grader and stop_after_move on 4 for the hardened one.

## Properties

Kind 1, in `check`:
- shape, names, room of the series, open day in the period, `granted` fits `blocked_by`
- order by date, start, room; among equals never a lower priority first
- at most `times` bookings per series; no more bookings at one day and start than the entries that could explain them
- unmoved bookings are at least `every` weeks or months apart
- granted bookings of a room don't clash
- `blocked_by` names a series with a granted, clashing booking in that room and no lower priority

No property is of kind 2. Kind 3, in `changes` and `compare` (up to three of the five per input):
- "no effect", equal answer. Edits: start one step earlier with the new dates skipped; `first` elsewhere in its week; an end
  after everything; stray skips and moves; moves of skipped dates; priorities renumbered in the same order; added dropped
  bookings; lists in another order
- "restated": other ids, shift by weeks or 28 years, shift of the time of day
- "cut": a series written as two, one after the other
- "edited": skips, moves, closed day, shorter period. Compares which bookings are listed, not who gets the room
- "added": a booking considered last in a room (blocked by the granted one it starts with), and two overlapping moved dates of one
  series in a new room

## What no allowed property could catch

Nothing in set A. In general, `granted` and `blocked_by` are not checked in full, as that would work out the answer:
- the earliest-starting blocker is tested only through the added booking, when it starts with a granted one
- the order of equal priorities is tested only through "added", "cut", "no effect" and "restated"

## For the reviewer

Closest to the line: the bound on entries that could explain a booking (`_sources`), the two facts on clashes (`_granted_apart`,
`_blocker`), and the pinned rows in "added". Each is a separate function or comment block, so it can be struck alone.
`_likely_days` only picks where to edit; no property uses it as an expected value.

## Checks and deviations

- `scratch/stress.py` ran the right solutions on 5,500 generated inputs and their changes, 2,500 of them near the limits of the
  spec: no false rejection, no changed input that isn't allowed.
- No wrong solution was written, and set A was run only in the round. Deviations: none.

Outside this folder: I opened nothing. Two long command outputs were saved by the shell tool to its own folder, which I didn't
open; I saw their first lines, which were from set A here. The project's CLAUDE.md was in my context from the start: it describes
the study's setup and rules, but no solution or bug.
