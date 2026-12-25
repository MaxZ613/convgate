# Kinds of mistake: `click_sessions`

From the spec alone. The order means nothing.

| Kind | Rule it breaks | What the mistake is |
|---|---|---|
| missing user | An event without a user belongs to the next user on the device | It goes to the user before it, or is left out although a user follows. |
| devices apart | All events of a user are taken together | Sessions or repeated clicks are worked out for each device apart. |
| equal times | Events with the same time are taken as listed | They are put in another order, such as by type or user. |
| repeat compared with | A click is compared with the last click that was kept | It is compared with the click before it, removed or not, or with any earlier click on that page. |
| repeat limit | A click exactly `repeat` seconds later is still removed | The limit is off, so such a click stays. |
| removed clicks | Removed clicks play no part in the sessions | They still keep a session going, move its end, or give it a source. |
| idle limit | A gap of exactly `idle` seconds ends the session | Such a gap still belongs to the session. |
| longest session | An event exactly `max_length` after the first click still belongs | The limit is off by a second, or is measured from another event. |
| pings and idle time | Pings keep a session from going idle | Idle time is measured from click to click. |
| pings and the ends | Pings don't move the end of a session or begin one | A session ends at its last ping, or begins with a ping. |
| leaves | A `leave` closes the session and sets its end | Later clicks join the session, or the session ends at its last click. |
| new source | A click with a different source begins a session | It stays in the session, or a click without a source begins one too. |
| source of a session | The first source among its clicks, however late | Only the first click is looked at, or the first source to appear begins a session. |
| average | Sessions with at least two clicks, a half rounded up | Sessions with one click are included, or the average is rounded down or half to even. |
