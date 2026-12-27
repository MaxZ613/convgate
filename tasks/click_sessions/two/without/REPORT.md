# click_sessions

Rounds used: 1 of 3. Rereading the spec against the final files found nothing more to change.
Right solutions: both pass at 5, 20, 50 and 200 inputs on all 40 seeds, for both graders.
They also passed a scratch run (`scratch/extreme.py`): 1,500 inputs from each of three generators, one of them at the size
limits (300 events, times up to 2,000,000,000, limits of 0, 1 and 1,000,000). Every changed input was allowed.

## Inputs

`targeted_inputs.py`: small limits; each user's times sit on or beside `idle`, `max_length` and `repeat`; many equal times;
time 0; shared devices; unsigned events; a few inputs with few visits (for the average) and a few with up to 300 events.

## Properties on one output

- Kind 1: exact keys and types; sorted by start and user; a user's sessions don't overlap; `left_out` at most the unsigned
  events; users occur in the input; a user with a signed-in click has a session; length from 0 to `max_length`; start at
  a click, end at a click or leave; clicks and source are found between start and end; average within the lengths.
- Kind 2: no more clicks in the sessions than in the input.

## Changes, all kind 3 (each generated input gets up to three)

- `new visitors`: up to 19 small visits by new users on new devices. Everyone else's sessions stay the same, `left_out` grows
  by the added unowned events, and each visitor adds the sessions one rule states: idle reached / not reached, pings,
  late signals, `max_length` for clicks and leaves, leave, second leave, other source, late source, five on repeated
  clicks, three on whose event it is.
- `same visits`: times moved and scaled, names replaced, list reordered (equal times keep their order), limits moved within
  the scaled unit; plus items without effect (same-second repeats, signals before and after everything, unowned events).
- `all signed out`: no event has a user any more, so all count in `left_out`; a few new visitors remain, whose average is
  stated by the rule (half rounded up, nearest, one-click sessions don't count, 0, null).

## What no allowed property could catch

- A wrong average on the original events when it stays within the shortest and longest length: recomputing it from the
  sessions would work the field out. Such mistakes are caught only through `all signed out`.
- A wrong answer that needs a combination of rules found only in the original events, if it survives moving, scaling and
  renaming. The visits test one rule at a time.

## For the reviewer

- The visits state the sessions they add, as "an item added whose whole effect the spec states directly". They stand in one
  list (`VISITS`), so one can be struck without the others.
- The bound on the average leaves one value if only one session has two clicks or more.
- `compare` rebuilds what the change did from the seed in the change's name.

## Deviations

None. No wrong solutions were written or run. This folder held none, so the round tried right solutions only.
I opened nothing outside this folder. My session's context did include the repository's CLAUDE.md (project instructions),
which describes the experiment in general but no solutions.
