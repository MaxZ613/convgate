# Kinds of mistake: `bus_timetable`

From `spec.md` alone. The order says nothing about how likely a kind is.

| Kind | Rule it breaks | The mistake |
|---|---|---|
| `night-trips-lost` | Service times go on past midnight | Departures after midnight that belong to an earlier service day, or to tomorrow's, are missing from the board. |
| `wrong-day-name` | `day` is the service day | A departure after midnight is reported under the date on the clock. |
| `update-by-clock-date` | An update applies to a service day | Updates are matched to the date on which the bus leaves, not to its service day. |
| `period-end-out` | `from` and `to` are both included | A calendar doesn't run on the first or the last day of its period. |
| `holiday-weekday` | A holiday counts as a Sunday | A holiday is treated in another way, such as its real weekday or a day without service. |
| `exception-too-weak` | An exception goes before everything else | An exception loses to the period, the weekday or the holiday. |
| `last-departure` | The final departure is the latest one not after `last` | A departure at `last` is missing, or one is added there although the interval doesn't reach it. |
| `early-bus` | An early departure is expected at its planned time | A negative delay moves the expected time forward. |
| `board-ends` | Later than `now`, at most `within` minutes after it | A departure exactly at one of the two ends is put on the wrong side. |
| `window-by-plan` | The expected time decides what is on the board | The planned time decides, so late buses vanish too soon or show up too early. |
| `order-by-expected` | The board is in order of planned time | Departures are sorted, and cut per line, by expected time. |
| `tie-order` | Equal planned times: line, trip, service day | Departures planned for the same moment come in another order. |
| `cancelled-counted` | Cancelled departures don't use up `per_line` | A cancelled departure takes a place of its line, or is itself cut off. |
| `limit-scope` | `per_line` is counted per line | The limit is applied to something else, such as each trip or the whole board. |
