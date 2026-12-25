# Kinds of mistake: `irrigation_plan`

From `tasks/irrigation_plan/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| rain limit | Days without watering: `rain_limit` or more | It waits for more than `rain_limit` millimetres. |
| off days in delay | Days without watering: off days don't count among the following days | It lets an off day use up a day of the delay. |
| rain on off day | Days without watering: a rain day is one even if it is an off day | It doesn't start a delay for heavy rain on an off day. |
| overlapping delays | Days without watering: each rain day's delay is counted from that day | It adds the delays up, or keeps only the first one. |
| next due day | Due zones: `interval` days after the actual watering | It counts from the day the zone was due, not from the day it was watered. |
| late zone | Due zones: a zone stays due until it is watered | It lets a zone that wasn't watered wait for its next turn. |
| percent rounding | Run time: rounded up, before rain is subtracted | It rounds down or to the nearest minute, or applies the percentage after the rain. |
| rain counted | Run time: rain after the last watering up to and including the current day | It counts the wrong days, such as only the current day or the day of the last watering too. |
| shortest run | Run time: less than `min_run` is skipped | It skips a run of exactly `min_run`, runs a shorter one, or stretches it. |
| skip as watering | Run time: a skip counts as being watered | It leaves a skipped zone due, or keeps counting the rain from before the skip. |
| queue order | Order and start times: due day, then longer run, then list order | It goes by the list, by the shorter run, or by the limits alone. |
| start before others | Order and start times: not before the start of a zone already placed | It fills an earlier free spot with a later zone. |
| closing time | Order and start times: a run may end exactly at `close` | It refuses such a run, or checks only that the run starts before `close`. |
| zone that doesn't fit | Order and start times: the zones after it are still placed | It stops placing zones for the day, cuts the run short, or lets the failed try hold later zones back. |
