# Report: click_sessions

Rounds used: 2 of 3. Both right solutions passed every seed at every size in both rounds. No made-up bugs were in the
folder, so the rounds say nothing about how many wrong solutions are caught. After round 1 the rereading found one thing
missing (sessions of one user with the same start must stay in order); after round 2 it found nothing to change.

## Targeted inputs
2 to 4 users with short histories. Times between events lie on and next to `idle`, `max_length` and `repeat`, or are 0.
Shared devices, missing users, late events of nobody, times at 0 and at 2,000,000,000, user names that sort differently by
character code. About 1 in 10 inputs is two pairs of clicks whose average is a half.

## Properties
On one output (`check`):
- kind 1: keys and types; order by start and user; known user; length from 0 to `max_length`; a click at the start; a click
  or leave at the end; number of clicks possible in that time; a length with one click needs a leave; source occurs
  there; no gap of `idle` or more and no leave inside a session; sessions of a user don't overlap; two neighbouring
  sessions have a reason to be two; `left_out` at most the events without a user; a click that can't be a repeat lies in a
  session; average between the shortest and longest length.
- kind 2: clicks plus `left_out` at most all events, at least the clicks that can't be repeats; also per user.

On changed inputs, all kind 3 (`changes`, `compare`), up to 4 per input:
- `scaled`: times and limits multiplied, limits moved within the slack this gives. Answer scales; both averages must fit one
  total length.
- `same`: users filled in or taken off where the spec says that is the same, other devices, events doubled, ignored pings
  and leaves, events of nobody (`left_out` grows by them), other names, shifted times, another listing order.
- `limits`: other `idle` and `max_length`, no sources, leaves turned into pings, a new user signing in last on all devices.
  Clicks per user stay, `left_out` becomes 0.
- `visits`: up to 10 new users on new devices, each with a few events whose effect one rule states. Other sessions stay, the
  average moves by the added lengths.

## For the reviewer: closest to the line
- `visits` states the sessions of the added events. It is meant as "items added whose whole effect the spec states".
- With only one session of two or more clicks, the average's bounds meet. With none, any number is rejected.
- With no session of two or more clicks before the change, `visits` fixes the new average from the added lengths.
- "Neighbouring sessions have a reason" is a necessary condition only; it fixes no field.

## What no allowed property catches for sure
- An average slightly off in a way that fits both the old and the changed input: recomputing it from the sessions is not
  allowed, so only bounds and relations between two averages are checked.
- A mistake in giving an event without a user to a user, if it is the same before and after every change. The changes
  touch only some of these events at a time.

## Deviations
Besides the tool I ran `scratch/fuzz.py`: the two right solutions against the properties on 7,000 inputs, 3,000 of them
extreme but allowed. It found no false rejection and no changed input that isn't allowed. No wrong solution was written.
I read `check.py` and the two right solutions, which lie in the folder; nothing was imported or copied from them into the
two files.

I opened nothing outside this folder. The project's CLAUDE.md was in my context from the start; it describes the
study in general and shows no solution or result.
