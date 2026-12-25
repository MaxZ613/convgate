# Version pick

The updater of a package manager looks at the releases of one package and picks the one to install. Version numbers follow
the package manager's own scheme, described here in full.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"releases": [{"version": str, "build": int, "released": "YYYY-MM-DD", "withdrawn": bool}, ...],
     "limits": [{"kind": "from" or "below" or "upto" or "not", "version": str}, ...],
     "current": str or null, "today": "YYYY-MM-DD", "wait": int}

| Field | Meaning |
|---|---|
| `build` | the build number of the release |
| `released` | the day the release came out; never after `today` |
| `withdrawn` | `true` if the maker has withdrawn the release |
| `limits` | what the user asks of the version |
| `current` | the version that is installed, or `null` if there is none |
| `wait` | how many days a release has to wait before it is offered |

`releases` and `limits` are in no particular order and may be empty. A kind of limit may occur several times. `current`
need not be among the releases. Equal versions, as defined below, never have the same `build`.

Sizes: at most 100 releases and 10 limits, `build` from 1 to 10000, `wait` from 0 to 365. Days are real calendar dates in
the years 2000 to 2099.

## Versions

A version is a number, which may be followed by `-` and a stage: `3`, `2.10`, `1.4.0.2`, `2.0-rc`, `2.0-beta3`.

The number has 1 to 4 parts separated by dots. Each part is a whole number from 0 to 999 without leading zeros. Parts that
are not written count as 0.

The stage is `preview`, `beta`, `rc` or `fix`, which may be followed directly by a counter from 1 to 99 without leading
zeros. A stage without a counter has the counter 1.

Versions are ordered by their number, part by part from the left, each part compared as a whole number. Versions with the
same number are ordered by stage: `preview` is lowest, then `beta`, then `rc`, then a version without a stage, then `fix`.
Versions with the same number and stage are ordered by the counter.

Two versions are equal if neither is lower than the other, however they are written.

A version with the stage `preview`, `beta` or `rc` is unfinished. All others are finished.

## Limits

A release has to meet all limits. With `V` for the version of the limit:

- `from`: the release is `V` or higher.
- `below`: the release is lower than `V`. If `V` has no stage, unfinished versions with the same number as `V` don't meet the
  limit either.
- `upto`: the release's number, cut to as many parts as are written in `V`, is `V` or lower. The parts cut off and the stage
  of the release don't matter. `V` never has a stage here.
- `not`: the release is not equal to `V`.

## Releases on offer

A release is on offer if it meets all limits and none of the following rules it out:

- An unfinished release is ruled out, unless one of the `from` limits has an unfinished version with the same
  number as the release.
- A withdrawn release is ruled out, unless its version is equal to `current`.
- A release is ruled out until more than `wait` days have passed from `released` to `today`. Releases with the
  stage `fix` don't have to wait.

## The pick

The pick is made among the releases on offer whose version is not lower than `current`. If `current` is `null`, all
releases on offer take part.

The first part of a version's number is its line. If `current` is not `null`, the pick comes from the lowest line that has a
release taking part. If `current` is `null`, it comes from the highest such line.

Within that line, the highest version is picked. Of releases with equal versions, the one with the highest `build` is picked.

## Output

    {"offered": [{"version": str, "build": int}, ...], "pick": {"version": str, "build": int} or null}

- `offered` lists all releases on offer, those lower than `current` included, highest version first. Releases with equal
  versions are listed by `build`, lowest first.
- `pick` is `null` if no release takes part.
- `version` is written as in `releases`.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
