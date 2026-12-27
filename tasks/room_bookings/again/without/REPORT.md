# room_bookings: report

Rounds used: 1 of 3. The reread after it found nothing to change. The folder has no made-up bugs, so a round only showed
that both right solutions pass (40 of 40 seeds at 5, 20, 50 and 200 inputs, both graders). How much the graders catch was
not measured. The properties also held on about 8,000 extreme allowed inputs from a script in `scratch/`: 4,000 on the
final files, 4,000 on the version just before the last edits.

## Properties in `check` (all kind 1)

- shape: exact keys and types; `blocked_by` is null exactly for granted bookings
- names: the series exists and the room is that series' room
- days: inside the period and not closed
- possible: each booking is on a day and start the series allows, or where one of its moves puts it
- numbers: at most `times` bookings per series; no repeats that no move explains
- order: date, start, room, then falling priority
- granted_apart: no two granted bookings of a room clash
- blockers: `blocked_by` names a granted, clashing booking of the room whose priority is not lower

## Changes and `compare` (all kind 3), usually 3 per generated input

- same bookings: every entry stays, up to new names and shifted days. Combines: new order of lists, rooms and series;
  equal priorities split by place; `first` moved on over days that don't matter; skips and moves without effect; renaming;
  a shift by whole weeks (weekly-only inputs); up to 3 added rooms whose whole effect the spec states (earliest blocker,
  moved in place, order by original date, place of moved ones).
- other dates: per series an added skip, an added move, an earlier `stop`, a smaller `times`, or `first` one week or month on.
- fewer days: shorter period, more closed days.
- put ahead: one series gets the highest priority of its room; if it was fully granted, grants stay.
The last two alternate at random.

## Most open to a reviewer's objection

- The added rooms have an answer that is fixed in advance. The property speaks of the change (old entries stay, these come).
- `blockers` with `granted_apart` narrows `granted` a lot, but neither says which of two equal-priority bookings goes first.

## What no allowed property catches, or only partly

- A series date missing in the same way before and after every change (for example a series left out altogether).
  Requiring it to be there would mean working out the dates.
- A wrong grant or blocker between moved bookings in the generated rooms, when the output is consistent in itself.
  Only the small added rooms test those tie-breaks.
- Months without the day being counted among `times`: only seen through the smaller `times` and moved `first` changes, so
  not on every input.
- The generator uses `every` up to 5 only; 6 to 12 are allowed but not aimed at.

## Deviations and outside view

- No wrong solutions were written or run. `check.py` was not opened.
- Nothing outside this folder was opened or listed. Project instructions (CLAUDE.md) and two short messages from the
  coordinating session were already in my context at the start; they name the sets but show no wrong solutions.
