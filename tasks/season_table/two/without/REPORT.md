# season_table

**Rounds used: 1 of 3.** Rereading the spec against both files after it found nothing to change, so its files are final.
Both right solutions pass on 40 of 40 seeds at every size, with both graders. A throwaway check (`scratch/fuzz.py`) also ran them on
4000 targeted, 3000 plain random and 4000 extreme inputs (up to 30 events, days at 2000-01-01 and 2099-12-31): no changed input
was disallowed and no property rejected them. No wrong solutions were written or run, so how much is caught is not measured.

## Properties in `check`

| Kind | Property |
|---|---|
| 1 | shape, keys, integer types; every player of the input once |
| 1 | ranked first, the others alphabetical; ranks 1, 2, 2, 4; points never rise; a shared rank means equal points, names in order |
| 1 | no ranked player is below `min_starts`; no unranked player has as many starts as a ranked one |
| 1 | dropped days: the player's own, ascending, never a disqualification, at most starts minus `best` |
| 1 | points between 0 and (starts that count) x (points for first) |
| 1 | a later result with places at least as good is not dropped while the earlier one counts |
| 2 | starts add up to the number of results |
| 2 | points add up to at most what the events hand out; if nothing is dropped, at least that less the rounding of shared places |

## Changed inputs (all kind 3, at most 4 per input, picked at random)

- `same`: new order, names reversed, days shifted, zeros after `points`, cut-off moved between two events, sometimes an empty event or
  another `min_starts`. Only names and days change; `min_starts` moves only players between the two values.
- `finale`: a new event with everyone, `best` and `min_starts` one higher. A disqualification there changes nothing but starts. Players
  whose results all count gain exactly the (shared, perhaps halved) points of the new event. For others at least that.
- `extra`: a new event for one or two players, usually early. Never fewer points; exact gain if all count. If it is dropped, only
  the points of all results grow, which decides between players who were level. Sometimes combined with a trade as in `firsts`.
- `firsts`: if places 1 and 2 earn the same, the second becomes tied for first or trades with the first. Only the order changes, by
  first places that count.
- `copy`: an event repeated on another day on the same side of the cut-off. Of two equal results the earlier is dropped first.
- `room`: `best` one higher. Exactly one more result counts, worth no more than the average of those that counted before.

## What a reviewer may question

- `finale` and `extra` work out the points of the one added result (shared, halved) and compare the gain with it exactly. I read
  this as the kind 3 exception: the spec states the whole effect of the added result directly.
- The later-result property in `check` compares places and days, not points. It is one-way and doesn't fix `dropped`.

## What no allowed property (that I found) could catch reliably

- The points of a player with dropped results are only bounded, so a small error in one shared or halved result there can pass.
  It has to show in `finale`, `extra` or the totals.
- Which of two results with equal points but different places is dropped, when the earlier has the better place: this needs the points
  worked out. The properties don't check it in general.
- First places are only tested where places 1 and 2 earn the same, because otherwise the points change too. On plain random inputs that is rare
  (`firsts` fitted 61 of 3000).
- State kept between calls, unless it happens to change an answer.

## Deviations

None from the brief. Nothing outside this folder was opened, listed or searched, apart from running the Python named in the brief. The
project's instruction files were already in my context at the start; they hold no truth inputs or wrong solutions.
