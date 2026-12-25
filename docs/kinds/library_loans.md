# Kinds of mistake: `library_loans`

From `tasks/library_loans/spec.md` alone. One row per kind; the order means nothing.

| Kind | Rule it breaks | The mistake |
|---|---|---|
| `first_day_uncounted` | The day of borrowing or of the request is the first day of its period | The period is taken to begin on the day after, so it ends a day late. |
| `exceptions_misread` | `closed_dates` and `open_dates` are exceptions to the weekdays | One of the two lists has no effect, or loses against the weekday. |
| `due_on_closed_day` | A due date on a closed day moves to the next open day | The due date stays on the closed day, or moves the wrong way. |
| `renewal_base` | A renewal period begins on the day of the request | The renewal period is added to the due date the loan had. |
| `renewal_shortens` | A renewal never brings the due date forward | The due date is replaced even if the new one is earlier. |
| `renewal_count` | Every granted renewal counts, a refused one doesn't | Refused requests are counted as renewals, or a granted one that leaves the due date as it was isn't. |
| `request_deadline` | A request is refused if made after the due date that applies at that time | It is compared with another date than that one, or the due date itself is treated as too late. |
| `reservation_day` | Only a reservation from an earlier day than the request blocks it | Reservations of the same day, or of later days, block the request too. |
| `closed_day_return` | An item returned on a closed day is checked in on the next open day | The day of return is used as the day of check-in, or check-in is limited to `today`. |
| `overdue_day_count` | Overdue days are the open days after the due date up to and including the last day | Closed days are counted, or one of the two ends is wrong. |
| `grace_use` | Up to `grace` overdue days are forgiven, beyond that none are | `grace` is taken off every count, or the count equal to `grace` isn't forgiven. |
| `suspension_chain` | A suspension waits for a running one to end | Suspensions of one member run side by side. |
| `suspension_length` | A suspension lasts as many calendar days as overdue days, from the day after check-in | It starts on the day of check-in, or skips closed days. |
| `suspended_list` | Every suspended member is listed, latest `until` first, then by name | Members are left out because of `today`, or the order is another one. |
