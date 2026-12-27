# window_top

Rounds used: 1 of 3. The reread of the spec before the round found nothing more to change. There were no wrong solutions
in this folder, so the round only shows that both right solutions pass (40 of 40 seeds at every size, both graders).
How much the grader catches is not measured here.

## Properties

check:
- Kind 1: `count` lists; at most `k` pairs `[key, total]` in each; keys are text and occur in the input; totals are
  integers; no key twice in a list; totals never rise within a list.
- Kind 1: a total lies between the sum of the key's negative values and the sum of its positive values.
- Kind 1: a key is in at most as many lists as it has events.
- Kind 2: if `k` cuts nothing off and at least two pairs are listed, all totals together equal the values of all events
  between the first window's start and the last window's end.

changes and compare (all kind 3):
- "new top keys": two new keys, above all old totals, on the first and the last instant of windows, plus events of one
  of them just outside the whole range. They must lead those windows; the old ranking follows, cut at `k`.
- "larger k and new low keys": `k` raised to hold every key, plus new keys with totals 0 (+v and -v), 0 (one event)
  and below 0. They must show where they were added; the old list must be the top of the rest.
- "moved, renamed and reordered": times and `start` shifted together, keys renamed, events shuffled. Same ranking.

Comparisons allow any choice among tied keys, also at a cut.

## What no allowed property could catch

- No misreading I thought of is wholly out of reach. A mistake that depends on particular values or keys, and that
  treats an input and its changed versions alike, can get past the hardened grader; `check` alone doesn't work out
  windows or totals.

## For the reviewer

- The kind 2 total uses the outer edges of the whole range (start included, end excluded). It never tests which window
  an event is in. If it is struck, the rest stands without it.

## Extra checks

`scratch/stress.py` ran the two right solutions, with events shuffled, on 3000 targeted, 3000 random and 3000 extreme
inputs (up to 100 events, sizes near 2^53) and all their changes: no rejection, no input that isn't allowed, `data` unchanged.
"new top keys" is left out where an input has no room for it (events or sums at the limit).

## Deviations

None. No wrong solution was written or run. `check.py` was not opened. `convgate/` was read, not changed.
Nothing outside this folder was seen.
