# click_sessions: report

**Rounds used: 1 of 3.** Done: at 200 inputs every set A bug passes on 0 of 40 seeds for both graders, and both right
solutions pass on all 40. The files are unchanged since that round.

## Bugs that still get past, seeds out of 40

| Bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| devices_apart | 0 | 0 | 0 | 0 |
| equal_times | 9 | 0 | 9 | 0 |
| leaves | 0 | 0 | 0 | 0 |
| longest_session | 7 | 0 | 7 | 0 |
| pings_and_idle_time | 2 | 0 | 2 | 0 |
| removed_clicks | 15 | 0 | 18 | 0 |
| repeat_compared_with | 21 | 0 | 24 | 0 |

At 50 inputs, up to 6 (targeted) and 10 (hardened) seeds still let the last two through.

## Properties

On one output (`check`):
- Kind 1: shape and types; sorted by start and user; a user's sessions don't overlap; no average without a session of two
  clicks; average between the shortest and longest length; left_out at most the events without a user; known users.
- Kind 1, per session: starts at a click, ends at a click or leave; at most `max_length` long; 1 to all clicks of that time;
  one click and a later end needs a leave; no idle gap inside; nothing after a leave; its source is one of its clicks';
  no click with another source inside; every click that can't be a repeat lies in a session.
- Kind 2: clicks counted are at most those in the input, and at least those that can't be repeats.

On a changed input (`changes`, `compare`), three every time and one of the last three:
- `nothing` (kind 3): several edits without effect at once: relisting, repeated clicks added, ignored pings and leaves added,
  signals doubled, users removed or filled in from the next event on the device, devices changed, ownerless events added.
- `stretch` (kind 3): times and limits multiplied, equal times set apart as listed. Same sessions; average on the new scale.
- `visits` (kind 3): separate visits of new or known users add just their own sessions and move the average by their length.
- `one source` (kind 3): a user with at most one source gets it on all clicks, or none. Only the source field changes.
- `more pings` (kind 3): a shorter `idle` with the gaps filled by pings. Same output.
- `other limits` (kind 2, no source left: kind 3): other `idle` and `max_length`. Same clicks per user, same left_out.

## For the reviewer

Closest to the line: the rows expected in `visits` (from a click, pings, perhaps a click, perhaps a leave), and
`_surely_kept`, a sufficient condition for a click to be kept. It does not decide every click.

## What no allowed property could catch

Nothing in set A. Not checked by any property, because it would work out the answer: that `average` equals the mean of the
output's own sessions, and that `left_out` equals the count of ownerless events. Both are only tested through changes.

## Deviations

- None from the rules of the brief. Besides the tool, a script in `scratch/` ran the two right solutions on 12,500 inputs
  (mine, plain random, and odd ones with extreme sizes) to check that the properties hold and the changes are allowed.
  Set A was read, and run only by the tool in round 1.
- `more pings` rarely applies to plain random inputs (15 of 1,500), since it needs every user known and no repeats.

## Anything seen outside this folder

I opened nothing outside. The project's and the user's CLAUDE.md were in my starting context; they describe the study's setup
(sets B and C, kept-aside solutions exist) but no solution or bug. One long command output was saved by the harness outside the folder;
I didn't open it, and it held only files from here.
