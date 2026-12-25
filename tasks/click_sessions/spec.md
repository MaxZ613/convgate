# Click sessions

A website records what its visitors do as single events. This function groups the events of each user into sessions
and reports the sessions, together with their average length.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write files.

## Input

    {"events": [{"time": int, "device": str, "user": str or null, "type": "click", "ping" or "leave",
                 "page": str or null, "source": str or null}, ...],
     "idle": int, "max_length": int, "repeat": int}

| Field | Meaning |
|---|---|
| `time` | when the event happened, in whole seconds |
| `device` | the device it came from |
| `user` | the user signed in on the device, `null` if nobody was |
| `type` | `click` for a click, `ping` for the sign of life an open page sends, `leave` when the user closes the site |
| `page` | the page clicked on; `null` for a `ping` or `leave`, never for a `click` |
| `source` | the campaign or link that brought the user to the page, `null` if there is none; always `null` for a `ping` or `leave` |
| `idle` | the time without events that ends a session, in seconds |
| `max_length` | the longest time a session can last, in seconds |
| `repeat` | the time within which clicks count as repeated, in seconds |

`events` is in no particular order and may be empty. Wherever this page speaks of events before or after each other,
it means the order by `time`; events with the same `time` are taken in the order in which they are listed.

Sizes: at most 300 events. Times run from 0 to 2,000,000,000. `idle` and `max_length` run from 1 to 1,000,000,
`repeat` from 0 to 1,000,000. `device`, `user`, `page` and `source` consist of 1 to 20 characters from `a` to `z`, `0`
to `9`, `-` and `/`.

## Users

An event without a user belongs to the user of the next event after it on the same device that has one, however much
later that is. If there is no such event, it is left out of everything below.

All events of a user are taken together, whatever device they came from.

## Repeated clicks

Repeated clicks are removed before the sessions are formed. The clicks of a user are gone through in order. A click is
removed if the last click of that user that was kept is on the same page and at most `repeat` seconds earlier. Pings
and leaves between the two don't matter. Removed clicks play no part in the sessions.

## Sessions

The remaining events of a user are gone through in order. A session begins with a click and is open from then on. Each
further event belongs to the open session unless that session has ended. The session has ended before an event if

- the event comes `idle` seconds or more after the latest event of the session,
- the event comes more than `max_length` seconds after the first click of the session, or
- the session contains a `leave`.

A click also ends the open session if it has a source, the session has one too, and the two differ. The source of a
session is the first source that any of its clicks has. As long as none of them has one, the session has no source.

A click that doesn't belong to the open session, or comes when none is open, begins a new one. A ping or leave in the
same situation is ignored.

A session starts at its first click. It ends at its last click, or at its `leave` if it has one. Pings keep a session
from going idle, but they don't move its end.

## Average length

The length of a session is the time from its start to its end. The average is taken over the sessions with at least
two clicks and rounded to the nearest whole second. A half is rounded up.

## Output

    {"sessions": [{"user": str, "start": int, "end": int, "clicks": int, "source": str or null}, ...],
     "average": int or null,
     "left_out": int}

- `sessions` is sorted by `start`. Sessions with the same `start` are sorted by `user`, compared character by
  character by character code, and those of the same user stay in the order in which they began.
- `clicks` is the number of clicks in the session. Removed clicks don't count.
- `source` is `null` if the session has no source.
- `average` is `null` if no session has at least two clicks.
- `left_out` is the number of events left out because they belong to no user.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
