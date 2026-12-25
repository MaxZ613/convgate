# Kinds of mistake: `window_top`

From `tasks/window_top/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| window edges | Output: the start of a window is included, the end is excluded | It leaves out an event exactly at the start, or counts one exactly at the end. |
| window origin | Output: window `i` begins at `start + i*width` | It lines the windows up with multiples of `width` or with the first event. |
| outside events | Output: events outside every window are ignored | It puts events before the first or after the last window into the nearest one. |
| key total | Output: `total` is the sum of `value` | It counts events, or keeps only one value per key. |
| order | Output: largest totals first | It sorts by key, smallest first, or by size without the sign. |
| cut at k | Output: up to `k` pairs, also when a tie crosses the cut | It keeps every key tied at the cut, or one key too many or too few. |
| ranking scope | Output: the largest totals of each window | It picks the top `k` keys over all events and shows only those in each window. |
| low totals | Output: a total of 0 or less counts like any other | It leaves out keys whose total is 0 or negative. |
| absent keys | Output: a key with no event in the window is left out | It lists keys from other windows with total 0. |
| empty windows | Output: `count` lists, `[]` for a window with no events | It leaves out windows without events, or stops after the last event. |
