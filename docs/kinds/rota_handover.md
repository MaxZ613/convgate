# Kinds of mistake: `rota_handover`

From `tasks/rota_handover/spec.md` alone. One row per kind; the order means nothing.

| Kind | Rule it breaks | The mistake |
|---|---|---|
| `lost_place` | People who are passed over keep their place in the queue | The rota goes round in a fixed order, so whoever is passed over waits a full round. |
| `day_off_overlap` | A person is free only if no part of the turn falls on a day off | Only some of the dates that the turn touches are looked at, or one that it doesn't touch. |
| `row_of_turns` | Nobody is planned for two turns in a row | The rule is left out, or it also looks past a vacant turn. |
| `vacant_turn` | A turn nobody can take is vacant, and the queue stays as it is | Somebody gets the turn all the same, or the queue moves on. |
| `void_swap` | A swap is void if somebody isn't free for the turn they would get | The swap is made regardless, or only half of it is made. |
| `swap_in_a_row` | A swap may give somebody two turns in a row | Such a swap is treated as void. |
| `swap_sequence` | Swaps apply one after the other to the people who have the turns at that moment | Each swap looks at the planned rota, or they are applied in another order. |
| `swap_with_vacant` | A swap with a vacant turn moves the person there | The swap is ignored, or the person ends up with both turns or neither. |
| `cover_priority` | Where covers overlap, the later one in the list holds | The earlier one in the list holds, or the one that starts later. |
| `cover_reach` | A cover also holds on a day off and over a vacant turn | The cover is ignored in one of these cases. |
| `stretch_merge` | A stretch runs on if the person stays the same, also for nobody | Entries end at each change of turn or cover, or vacant time is left out. |
| `report_cut` | What lies outside `report` plays no part in the points | Points come from the full stretch, or stretches reach outside the reported time. |
| `weekend_time` | Time on a Saturday or Sunday, by the calendar date, counts twice | The whole stretch or turn is judged by the day on which it starts. |
| `points_rounding` | The points of each stretch are rounded up once, after the doubling | The sum per person is rounded instead, or parts of a stretch are, or rounding goes down. |
