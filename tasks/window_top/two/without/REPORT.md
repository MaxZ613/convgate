# Report: window_top

Rounds used: 1 of 3. Rereading the spec against the two files then found nothing to change.
Right solutions passed 40 of 40 seeds at every size, on targeted and plain random inputs. A scratch script
(`scratch/edge.py`) also ran them on 6,000 inputs, 4,000 of them with extreme sizes: every changed input was allowed
and no property rejected a right answer.

## Properties

In `check`:
- Kind 1: `count` lists; at most `k` pairs; `[string, integer]`; keys occur in the input; no key twice in a window;
  largest first; a total lies between the sum of the key's negative values and the sum of its positive ones; a key is in
  no more windows than it has events.
- Kind 2: if all events lie inside the covered time, `k` is at least the number of keys and there are at least 2 windows, each
  key's totals over all windows add up to its values.

In `changes` and `compare` (two changes per input):
- Kind 3, `added`: events of new keys on both sides of window edges, outside all windows, with total 0, negative, repeated and tied, and
  a `k` large enough for every key. The new keys show exactly where the spec puts them; the old keys' lists only get longer.
- Kind 3, `rewritten`: `start` and all `t` shifted, values scaled, events reordered, some split in two, keys renamed.
- Kind 3, `mirrored` (about 3 in 10 inputs, in place of `rewritten`): time reversed, so the lists come in reverse order.

## What no allowed property could catch

- A mistake that depends only on the original events and survives all the changes, such as one that needs a particular
  number of events, or that treats a whole window's old keys wrongly in the same way before and after.
- A wrong total is compared with its changed version, not with the right value, except for the new keys and where kind 2 applies.
- Mistakes that need inputs the generator doesn't make (for example `k` near 2^53) are not looked for.

## Points for the reviewer

- `added` passes the new keys' windows and totals to `compare` through the change's name, as JSON. They are known from where the
  events were put, not worked out from the input.
- `added` also raises `k`, so one change has two stated effects.
- Kind 2 is skipped for one window, where it would pin a total.

Deviations: none. Nothing outside this folder was opened, listed or searched.
The project's CLAUDE.md was in my context from the start; it describes the experiment but no wrong solutions.
