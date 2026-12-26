# window_top: report

**Rounds used:** 1 of 3. At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right solutions
pass on all 40.

Seeds (of 40) on which each bug still gets past:

| bug | targeted, 5 / 20 / 50 / 200 | hardened, 5 / 20 / 50 / 200 |
|---|---|---|
| absent_keys | 0 / 0 / 0 / 0 | 21 / 1 / 0 / 0 |
| order | 3 / 0 / 0 / 0 | 3 / 0 / 0 / 0 |
| outside_events | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| ranking_scope | 3 / 0 / 0 / 0 | 4 / 0 / 0 / 0 |
| window_origin | 4 / 0 / 0 / 0 | 4 / 0 / 0 / 0 |

So at 20 inputs only absent_keys gets past the hardened grader, on 1 seed; at 200 none does.

## Properties

In `check`:
- kind 1: `count` lists; at most `k` pairs; `[string, integer]` pairs; keys occur in the input; no key twice in a window;
  totals largest first; no more pairs than events.
- kind 2: all totals add up to the values of the events between `start` and the end of the last window. Only used when `k` is
  at least the number of keys, with more than one key and window. It does select events by time, for the whole span only.

In `changes` / `compare` (all kind 3, one of each per generated input where it fits):
- `new keys`: windows each get a key new to the input, on the first or last time of the window or both. The new pair takes
  its place by its total, the others stay, the last one goes if there is no room; other lists don't change.
- `same events`: a shift of `start` and all times, a new order, renamed keys, events split in two, events added outside
  every window. Same lists, with the new names.
- `other range`: `start` moved by whole windows, other `count` and `k`. Windows in both inputs agree up to the smaller `k`.
- `scaled`: every value times one number, sometimes negative. For a negative one, a list that `k` cut is compared by length only.

Ties are left open in all comparisons: at a full list, keys tied at the last total are not compared.

## What no allowed property could catch

Nothing in set A. A limit by construction: with a full list, a wrong key at the last place is only noticed if it isn't in the
input or is already listed, since it could be a tied key.

## Deviations and checks

- No deviations from the brief. I wrote and ran no wrong solutions; set A ran only through the tool, in the one round.
- `scratch/look.py` ran the two right solutions on 6,000 extreme inputs (sizes near 2^53, 100 events, 50 windows, many ties) and
  19,128 changed ones: every changed input was allowed, `data` was left as it was, and no property rejected them.
- I read `check.py`, which the brief lists as part of the task folder; neither file imports or copies it.
- I opened nothing outside this folder. The general project instructions (CLAUDE.md) were in my context from the start. They
  describe the study and its sets, but show no solutions of sets B or C.
