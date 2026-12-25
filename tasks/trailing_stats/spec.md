# Trailing statistics

The monitor receives samples of one measured quantity at irregular times. For every sample it reports how the sample
compares with the ones that came in shortly before it.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"samples": [{"time": int, "value": int or null}, ...],
     "restarts": [int, ...],
     "span": int, "min_samples": int, "max_missing": int, "trim_over": int, "limit": int}

| Field | Meaning |
|---|---|
| `time` | when the sample was taken, in whole seconds |
| `value` | the measured value, which may be negative, or `null` if the value is missing |
| `restarts` | the times at which the device was restarted, in whole seconds |
| `span` | the length of the window, in seconds |
| `min_samples`, `max_missing` | what a window needs to be usable |
| `trim_over` | the number of values above which the mean is trimmed |
| `limit` | the distance from the mean at which a sample is flagged |

`samples` and `restarts` are in no particular order, and either may be empty. Several samples may have the same time, even
with the same value; each one is a sample of its own. No two restarts have the same time.

Sizes: at most 200 samples and 20 restarts, `span` from 1 to 1,000,000, `min_samples` from 1 to 200, `max_missing` from 0 to
200, `trim_over` from 2 to 200, `limit` from 1 to 1,000,000. Times run from 0 to 2,000,000,000 and values from -1,000,000
to 1,000,000.

## Windows

Every sample has a window that holds earlier samples. The window of a sample taken at time `t` holds the samples taken from
`t - span` up to `t`, including those at `t - span` and excluding those at `t`. So neither the sample itself nor any other
sample with the same time is in it.

A restart cuts windows short. The window of a sample taken later than a restart holds no samples taken before that restart.
Samples taken at the very time of a restart don't count as taken before it, and their own windows are not cut by it.

## Usable windows

A window is usable if all of these are true:

- it holds at least `min_samples` samples, where missing ones are counted too;
- at most `max_missing` of its samples are missing;
- at least one of its samples is not missing.

## Mean

The mean of a usable window is taken over the values of its samples that are not missing. If there are more than `trim_over`
of these values, the mean is trimmed: one highest and one lowest value are left out of it.

The mean is rounded to the nearest whole number. If it is exactly halfway between two whole numbers, it is rounded to the
one closer to zero.

## Rank

The rank says where a sample's value stands among the values in its window, including those that trimming leaves out of the
mean. The sample's own value and the values in the window are put in order from highest to lowest and get the places 1, 2, 3
and so on. Equal values all have the last of the places they take up together: if two values share the top, both have
rank 2.

A sample has a rank if its value is not missing and its window is usable.

## Flagged samples

A sample that has a rank is flagged if its value differs from the rounded mean of its window, in either direction, by
`limit` or more.

In the windows of later samples, a flagged sample is a missing one.

## Output

A list with one entry per sample, including samples whose value is missing:

    {"time": int, "samples": int, "missing": int, "mean": int or null, "rank": int or null, "flagged": bool}

- `time` is the time of the sample.
- `samples` is the number of samples in its window, and `missing` is how many of these are missing. Both are filled in even if
  the window is not usable.
- `mean` is the rounded mean, or `null` if the window is not usable. A sample whose own value is missing still gets the
  mean of its window.
- `rank` is `null` if the sample has no rank.
- `flagged` is `true` if the sample is flagged.

The list is ordered by `time`, latest first. Samples with the same time are in the order in which they appear in `samples`.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
