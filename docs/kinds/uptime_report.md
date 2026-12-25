# Kinds of mistake: `uptime_report`

From `tasks/uptime_report/spec.md` alone. The order means nothing.

| Kind | Rule it breaks | The mistake |
|---|---|---|
| report end | A report covers `start` to `end`, both included | The last minute of a report is left out. |
| window end | A window covers `start` up to but not including `end` | The minute `end` of a window is excused too. |
| who counts for the quorum | At least `quorum` different probes | Overlapping reports of one probe are counted as if they came from several. |
| size of the quorum | At least `quorum` probes | A minute is called bad with a different number of probes than `quorum`, such as one or `quorum + 1`. |
| join limit | `join_gap` or fewer minutes between | A distance of exactly `join_gap` is not joined, or is measured one minute off. |
| time between stretches | The minutes between joined stretches count as down | Stretches become one incident, but the good minutes between them are left out of the down time. |
| length limit | Shorter than `min_length` is discarded | An incident of exactly `min_length` minutes is discarded. |
| join before discard | Incidents are discarded after joining | Short stretches are thrown away before they can be joined. |
| maintenance shapes incidents | Incidents come from the reports alone | Excused minutes shorten or split an incident before its length is checked or before it is counted. |
| notice | Announced `notice` hours or more before | A window announced exactly `notice` hours before is refused, or a late one is accepted. |
| allowance period | `allowance` minutes in each month | The allowance is used up over the whole report or per window, not per month. |
| allowance overrun | The earliest `allowance` minutes stay excused | A month over the limit loses all its excused minutes, or keeps all of them. |
| service time | Excused minutes are no service time | Excused minutes are taken out of the down time but stay in the time divided by. |
| month of an incident | Counted in the month of its first minute | An incident across a month's end is counted in both months, or in the one where it ends. |
