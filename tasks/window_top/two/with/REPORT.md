# window_top

Rounds used: 1 of 3. The round caught every bug of set A at 200 inputs, so the files are final.

## Bugs that still get past (of 40 seeds)

- At 20, 50 and 200 inputs: none, for both graders.
- At 5 inputs, targeted: ranking_scope 1, window_origin 3. Hardened: absent_keys 7, ranking_scope 2, window_origin 6.
- Both right solutions pass on 40 of 40 seeds at every size, and the properties hold for them on the tool's plain random inputs.

## Properties

`check`
- Kind 1: `count` lists, each of at most `k` `[string, integer]` pairs; keys occur in the input; no key twice in a list;
  largest first; no more pairs in all than events in the windows.
- Kind 2: if `k` is at least the number of keys, all totals add up to the values of all events in the windows. Left out for
  one key and one window, where it would pin the total.

`changes` and `compare` (all kind 3, up to 3 changes per input)
- moved: `start` and every `t` shifted alike, events shuffled, keys renamed, every event doubled where it fits, `k` changed.
  The lists, cut at the smaller `k`, must match with new names and doubled totals.
- outside: large events added just before the first window, at the end of the last one, and further out. Nothing may change.
- new keys: in up to 3 windows, new keys with a large total at the first instant, a very negative one at the last instant,
  and one whose values cancel to 0. Each joins the list of its own window, which is still cut at `k`; other lists stay.

Ties: only totals are compared for keys tied at the cut, and the order of ties is free.

## For the reviewer

- "new keys" is the closest to the line. It takes the parent's output, adds the new pairs and cuts at `k`. It relies on the
  effect that the spec states for an added item, and never works out the total of a key that was already there.
- "moved" bundles five known effects in one changed input, to save inputs. Striking one means editing that function.

## What no allowed property could catch

Nothing in set A. In general, a mistake that is the same before and after every change, and keeps the overall sum, would get
past the hardened grader. An example is events of existing keys put in a wrong window in a way that new keys are not.

## Deviations

None. No wrong solution was written or run outside the tool, and no scratch files were made.

## Outside this folder

I opened, listed and searched nothing outside this folder. The project's CLAUDE.md was in my context from the start,
without my opening it. It describes the study in general (that sets B and C exist, and the example conventions "[a, b) windows, UTC
days, ddof=1"), and names no unseen wrong solution.
