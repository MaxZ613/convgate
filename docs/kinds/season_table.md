# Kinds of mistake: `season_table`

From `tasks/season_table/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| end of the list | Points for a result: places beyond the end of `points` earn 0 | It gives them the last points in the list. |
| shared points | Points for a result: tied players share the points of their places, rounded down | It gives each the points of the place, or rounds the share another way. |
| half day | Points for a result: the early season includes `half_until` | It gives full points on `half_until` itself. |
| half points | Points for a result: the points a player got are halved and rounded up | It rounds down, or halves the listed points before they are shared. |
| disqualification dropped | Results that count: a disqualification is never dropped | It drops it like any other result with 0 points. |
| disqualification for free | Results that count: a disqualification uses up one of `best` | It counts `best` other results on top of the disqualifications. |
| best results | Results that count: those with the most points | It chooses by place, by points before halving, or by date. |
| equal results | Results that count: with equal points, the later day counts first | It keeps the earlier day. |
| starts | Ranking: every result is a start, and `min_starts` of them are enough | It leaves out dropped results or disqualifications, or asks for more than `min_starts`. |
| players not ranked | Ranking and Output: they follow the others, with rank `null` | It leaves them out, or lets them take up a rank. |
| first places | Ranking: the first places among the results that count, shared ones included | It leaves this step out, ignores shared first places, or counts dropped ones. |
| points of all results | Ranking: then the points of all results, dropped ones included | It leaves this step out, or adds up only the results that count. |
| shared rank | Ranking: players still equal share a rank, and the ranks after them are skipped | It numbers them one after another, or doesn't skip ranks. |
| listing order | Output: a shared rank and players without a rank in alphabetical order, `dropped` earliest first | It keeps the input order, or lists dropped days by points. |
