# version_pick: report

Rounds used: 1 of 3. The reread before it added the equal-version case to "one release"; a reread of spec.md after it found
nothing more to change. Both right solutions pass on all 40 seeds at every size, and on the plain random inputs. The tool had
no wrong solutions to try here, so nothing in this folder measures how many mistakes the graders catch.

A scratch script (`scratch/stress.py`) also ran the properties with both right solutions on 6000 extreme inputs (first and last
allowed days, parts up to 999, 100 releases, 10 limits) and 3000 targeted ones: every changed input was allowed, `data` stayed as
it was, and no right answer was rejected. It was rerun after the last edit.

## Properties

`check`, all kind 1:
- shape: exact keys, text versions, whole-number builds
- every offered (version, build) pair occurs in `releases`, written as there; none twice
- `offered` is ordered by version, highest first, equal versions by build, lowest first
- the pick is on offer, and not lower than `current`

`changes` and `compare`, all kind 3. Each input gets the first two and two of the other four:
- rewritten (no effect): new order, other spellings, a shift of a number part, counter or build, other days on the same side of the
  wait, any day for `fix`, the withdrawn flag of releases equal to `current`, limits that add nothing or ask the same
- idle releases (no effect): added releases that one rule rules out (each kind of limit, unfinished, withdrawn, waiting)
- related releases: an added release with the number of one that is there must be on offer if that one is; an equal one of the
  same day and flag also only if. The pick stays or goes to an added one, and goes to an equal version with a higher build
- one release: other offers stay; if it is on offer, it takes over the pick exactly when line, version and build say so
- one limit: exactly the offers that don't meet the new limit go; only an unfinished `from` can let others in
- other current: offers that aren't withdrawn stay; the pick moves only as a higher, lower or null `current` allows

No property of kind 2: the spec has no totals.

For the reviewer, closest to the line: "one release" and "one limit" state the whole effect of one added item, so they use the
spec's pick rule for old pick against new item, and the rule of the one added limit. Neither works out an answer from scratch.

## What no allowed property catches for certain

- A release wrongly left out or let in is seen only when a change touches the rule at fault. An answer that is wrong in the same
  way before and after every change passes.
- "null `pick` exactly when nobody takes part" is not checked directly, since that would pin the field. It is seen through "one
  release", when the added one comes on offer.
- When the pick disappears after a change, the new pick is only bounded, not known.

## Deviations

None from the brief. No wrong solutions were written or run. `check.py` was not opened. `convgate/harden.py`, `measure.py` and
`task.py` were read, not changed.

Nothing outside this folder was opened, listed or searched. My instructions, loaded automatically, included the project's
CLAUDE.md (general study rules, nothing about this task's solutions).
