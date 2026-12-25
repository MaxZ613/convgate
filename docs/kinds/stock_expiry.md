# Kinds of mistake: `stock_expiry`

From the spec alone. The order means nothing.

| Kind | Rule it breaks | What the mistake is |
|---|---|---|
| month end | A printed month ends on its final day | A month without a day gets another last day, such as its first day or the end of the month before. |
| arrival day | A batch can be used from the day after it is received | Orders on the day of arrival can use the batch too. |
| days to keep | The last day is at least `min_days` days after the order | The limit is off by a day, so the exact number of days is refused or one day too few is accepted. |
| hold ends | A hold covers `held_from` and stops on `held_until` | The first day of the hold or the day of release is put on the wrong side. |
| open hold | A hold without `held_until` goes on | Such a batch is treated as not on hold, or as held on one day only. |
| no expiry | Batches that don't expire come last and meet any `min_days` | They are put first, left out, or refused for orders with `min_days`. |
| equal last days | Fewest units left at that moment, then the order listed | Batches with the same last day are put in another sequence, such as by arrival, by units on arrival, or as listed. |
| single batch | One batch is used if it can cover the whole order | The order is split although one batch would do, or a later batch than the first possible one is chosen. |
| too large | An order that can't be covered takes nothing | The order gets the units there are, and later orders find them gone. |
| handling order | Orders go by date, then as listed | Orders are handled in another order, such as as listed throughout, or by size within a day. |
| moment of the count | The count is at the start of `count_on` | Orders or arrivals of that day are included in the count. |
| expired at the count | Only batches whose last day is before `count_on` are expired | A batch whose last day is `count_on` is counted as expired. |
| held stock | Units on hold are on hand | They are left out of the stock numbers. |
| warning period | The period begins with `count_on` and has `warn_days` days | The period is a day too long or begins a day late. |
