# Kinds of mistake: `trailing_stats`

From `tasks/trailing_stats/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| window start | Windows: samples at `t - span` are in | It leaves out samples taken exactly `span` seconds before. |
| own time in window | Windows: samples at `t` are out | It counts the sample itself, or others with the same time, as part of its window. |
| restart ignored | Windows: a restart cuts later windows | It lets windows reach back past a restart. |
| restart boundary | Windows: samples at the time of a restart | It treats samples taken at the very time of a restart as if they were on the wrong side of it. |
| minimum count | Usable windows: `min_samples` counts missing ones | It counts only samples with a value towards `min_samples`. |
| missing limit | Usable windows: at most `max_missing` missing | It doesn't check the number of missing samples, or is off by one at the limit. |
| trim threshold | Mean: trimmed above `trim_over` values | It trims at the wrong number of values, or counts missing samples towards that number. |
| trim amount | Mean: one highest and one lowest value are left out | It leaves out every copy of an extreme value, or only one end. |
| half rounding | Mean: halves go to the number closer to zero | It rounds a mean that lies exactly halfway in another direction. |
| tied rank | Rank: equal values have the last of their places | It gives equal values the first or the average of their places. |
| trimmed rank | Rank: values left out by trimming still count | It ranks a sample only among the values the mean was taken over. |
| flag limit | Flagged samples: `limit` or more, from the rounded mean | It flags only above `limit`, or compares with the mean before rounding. |
| flagged later on | Flagged samples: missing in later windows | It keeps using a flagged sample's value, or drops the sample without counting it as missing. |
| output order | Output: latest first, equal times in input order | It lists the earliest first, or turns samples with equal times around as well. |
