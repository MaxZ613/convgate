# version_pick

Rounds used: 1 of 3. A line-by-line rereading of the spec before the round led to two small additions (withdrawn copies of `current`
that break a limit; a `below` limit without a stage next to unfinished releases); after them nothing was left to change.
Both right solutions pass on all 40 seeds at every size, on plain random inputs, and in a scratch stress run (150 seeds each of
extreme, plain random and targeted inputs; all changed inputs allowed).

## Properties

`check`, all kind 1:
- shape and exact keys; integers are integers
- every entry is a release of the input, written as there
- `offered` is in the stated order, without repeats
- the pick is on offer, and not lower than `current`

`changes` / `compare`, all kind 3. Each input gets five changes, one from each group:

| Group | Change | Effect that must follow |
|---|---|---|
| 1 | `nothing_new`: releases a rule keeps off (withdrawn, waited exactly `wait` days, unfinished without a `from`, not meeting a limit), limits all releases meet | none |
| 2 | `limit_added` | exactly the releases that don't meet it go; only `from` with an unfinished version may let some in |
| 2 | `opened`: an unfinished release beside a finished one, and a `from` limit for its number | it is on offer if the finished one was |
| 3 | `copies`: other builds of versions, some at `wait` + 1 days, fixes of today | on offer like the original; highest build of the picked version is picked |
| 3 | `fixes`: a fix of today for versions without a stage | on offer if the plain version was; fix of the pick is picked |
| 3 | `line_above`: a release in a line above all | first on offer; picked only without `current` or if nothing was picked |
| 4 | `other_current`: null or a release's version, perhaps withdrawn now | only withdrawn releases change; the pick's line and bound |
| 4 | `some_left_out` | the others stay; a pick that is still there stays |
| 5 | `same_meaning`: order, spelling, days moved, `wait` and `today` raised alike | none |
| 5 | `renumbered`: parts, counters, builds mapped in the same order | the same releases |

## For the reviewer

- Most open to dispute: `limit_added` and `opened` apply the rule of the added limit to the earlier output (`_stays`). I read this as kind 3
  (one item whose whole effect the spec states). It never works out what is on offer from the input alone.
- `copies`, `fixes` and `line_above` name the new pick, relative to the old pick and only where the spec states the effect.

## What no allowed property catches directly

- That the pick is `null` although a release on offer takes part, or is from the wrong line or not the highest there, is not judged on a
  single input: together with the bounds it would pin the pick. It shows only through the changes.
- An answer that is wrong in the same way before and after every change (for example a release wrongly on offer when no change
  touches the rule that should rule it out) passes on that input. Other inputs or changes have to expose it.
- `line_above` needs an input without `below` and `upto` limits, and `opened` a version without a stage whose number no limit
  names; other inputs get another change of the group.

## Deviations

None from the brief. No wrong solutions were written or run. While testing, the right solutions showed mistakes in early versions of
`copies`, `fixes` and `nothing_new`; these were corrected before the round. Throwaway scripts are in `scratch/`. I read `convgate/harden.py`,
`measure.py` and `task.py`; I did not open `check.py`.

Seen outside this folder: no file or folder was opened or listed. The project's CLAUDE.md was in my starting context without my opening it.
