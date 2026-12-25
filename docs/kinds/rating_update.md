# Kinds of mistake: `rating_update`

From `spec.md` alone. The order says nothing about how likely a kind is.

| Kind | Rule it breaks | The mistake |
|---|---|---|
| `running-ratings` | A period uses the ratings at its start | A game is calculated with ratings already changed by earlier games of the period. |
| `difference-limit` | Differences count as at most 400 in either direction | The limit is missing or works in one direction only. |
| `rounding-when` | The change is rounded once per period | Each game's change is rounded and then added. |
| `rounding-half` | A half is rounded away from zero | A half goes to the even number, or always up. |
| `factor-choice` | Top by peak, `top` or more, before new | The factor follows the present rating, leaves out a peak of exactly `top`, or puts new before top. |
| `factor-moment` | New is judged by `games` at the start of the period | The games of the period itself are counted, or `new_until` games still count as new. |
| `unrated-opponent` | Games against an unrated opponent leave a player as they are | Such a game changes the rating or is added to `games`. |
| `pair-count` | The first `pair_limit` games of a pair in a period are rated | The limit is counted over all periods, per order of the names, or with forfeits. |
| `forfeit-rated` | Forfeited games are not rated | A forfeit changes ratings or is collected for a first rating. |
| `forfeit-part` | A forfeit counts as played for its winner only | It counts for both players, or for neither. |
| `first-rating-games` | Games are collected over the periods until there are `min_games` | Only one period's games are looked at, or one game too many is asked for. |
| `first-rating-value` | The average worth, rounded down, with the ratings of the time | The average is rounded in another way, or uses later ratings of the opponents. |
| `break-count` | Decay in each period after the first `grace` in a row | It starts a period early or late, happens once only, or the row isn't reset by play. |
| `decay-floor` | The loss stops at `floor`, lower ratings don't change | Decay goes below `floor`, or lifts a lower rating up to it. |
