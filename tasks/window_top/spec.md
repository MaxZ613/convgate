# Top keys per window

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"events": [{"t": int, "key": str, "value": int}, ...],
     "start": int, "width": int, "count": int, "k": int}

- `width`, `count` and `k` are at least 1.
- `events` is in no particular order and may be empty.
- `t`, `start` and `value` may be negative.
- Sizes: at most 100 events, `count` at most 50, `width` at most 3600, and every integer and every sum is below 2^53 in size.

## Output

A list of `count` lists. List `i` (from 0) covers the window `[start + i*width, start + (i+1)*width)`: the start is
included, the end is excluded.

List `i` holds up to `k` pairs `[key, total]`, where `total` is the sum of `value` over that key's events in the window.
It holds the keys with the largest totals, largest first.

- A key with no event in the window is left out.
- A key whose total is 0 or negative counts like any other key.
- A window with no events gives `[]`.
- Events outside every window are ignored.
- Keys with equal totals may come in any order. When a tie crosses the cut at `k`, any of the tied keys may be kept.

Totals are integers (`1`, not `1.0`).
