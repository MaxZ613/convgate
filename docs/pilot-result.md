# Pilot result, round 1 (2026-12-24)

Not for the authors of sets A and B or of the graders (`rules.md` section 2).

60 calls as `pilot.md` fixes them. All replies ended normally, none was unusable, and they cost $0.31.

| Task | Haiku 5.5 right | Sonnet 5.5 right |
|---|---|---|
| `window_top` | 10 of 10 | 10 of 10 |
| `utc_days` | 10 of 10 | 10 of 10 |
| `daily_z` | 10 of 10 | 10 of 10 |

`python -m convgate.pilot check` rebuilds this from the saved replies.

**Is the truth check blind?** No sign of it. One classic mistake at a time was planted in the models' own solutions, 18
in all: a window end included, ascending order, truncated division, the offset added, the deviation divided by `n`, the
day itself in its baseline. 15 were caught. The other 3 changed nothing: in two the events concerned had already been
filtered out, and one edit landed in a comment. The attempts aren't copies of each other either: 59 of 60 are different
programs. The script for this was a one-off and is not in the repo.

**By the rule in `rules.md` section 3:** 0 distinct convention mistakes per task is fewer than 1, so the specs are made
harder once and piloted again. If there are still fewer than 1, we stop and write up that models rarely slip here.

**What it doesn't show:** three tasks can't say how these models do on other conventions, and 10 attempts at one task
aren't independent evidence.
