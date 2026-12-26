# rota_handover: report

Rounds used: 1 of 3. The reread after it found nothing to change. Both tuning solutions pass both graders on 40 of 40
seeds at 5, 20, 50 and 200 inputs. The folder has no wrong solutions, so how many mistakes are caught is not known here.

## Properties on one output (`check`)

- Kind 1: shape, keys, time format, integer points, known names, one points entry per person.
- Kind 2: the stretches cover the reported time without gaps.
- Kind 1: neighbouring stretches have different people; stretches change only where a turn or cover starts or ends.
- Kind 1: a turn has one person (or nobody) in all of its uncovered time; that person has no day off in it.
- Kind 1, only without swaps: nobody has two turns in a row; no turn is vacant when two people are free for it.
- Kind 1: points in the right order, ties in the order of `people`; one to two points per hour plus rounding.
- Kind 2, if two or more people are on call: all points together fit the counted time, up to the rounding of stretches.

## Changed inputs (`changes` and `compare`), all kind 3

- "same answer", a random mix that must change nothing: a vacant turn first; a taken turn first with the queue set back
  accordingly, people passed over included; both; turns at the end; a person who is always away; swap pairs reversed,
  independent swaps reordered, a swap done twice; separate covers reordered, a cover split, a cover hidden under a later
  one or outside the report; days off moved to other dates of the same turns or put outside the rota, and shuffled.
- "day off added" (no swaps): no effect if the person did not have the turn; nothing before the turn changes.
- "swap added" at the end: exactly the two turns are exchanged, or nothing if void.
- "cover added" at the end: exactly its period changes. If it makes a separate stretch within one date, or of at most 30
  minutes, its person gains exactly the points of that stretch.
- "moved" by whole days with new names: stretches move along; points stay if the kinds of day stay, and double (up to
  rounding) between weekdays and weekend.
- "shorter report": stretches are only cut; nobody gains points.
- In the last four that keep names: whoever keeps all their stretches keeps their points.

Each generated input gets up to 3 changes: "same answer", one of day off / swap, one of cover / moved / shorter report.

## What no allowed property catches directly

- The exact planned person of a turn. Only relations between inputs test it, so a different but consistent queue rule
  (one that also meets every relation above) would pass.
- A turn wrongly left vacant when exactly one person is free. A check for it, together with the others, would amount to the
  spec's rule, so I left it out. The added first turns catch it only in some inputs.
- The exact points of a long stretch over several dates. Only bounds, the total and the relations test them. An error
  of a few points that leaves these intact can pass.

## Judgement calls for the reviewer

- "No day off in an uncovered turn" is a necessary condition, not the choice of a person, so I counted it as kind 1.
- The total of points adds up the counted time of the report. It is left out when only one person is on call, because it
  would then pin that person's points.
- "swap added" works out whether the added swap is void, and "cover added" the points of the added stretch: both are the
  effect of the change as the spec states it.

## Deviations and checks

- No deviations. I wrote and ran no wrong solutions.
- I read `check.py` and the two tuning solutions while reading the folder. Neither file imports or copies them.
- `scratch/stats.py` ran one tuning solution on 10,000 inputs (targeted, plain random, and extremes such as years 2000 and
  2099, 60 turns, 200 days off, 20 swaps and covers) and their changes: all allowed, no rejection, input left as it was.
  That was before a last small edit to the generator (how often everybody is away in turn 1); the tool's runs came after it.
- I opened, listed and searched nothing outside this folder. My instructions did show me the project's `CLAUDE.md` (its
  general description and rules, nothing about wrong solutions for this task).
