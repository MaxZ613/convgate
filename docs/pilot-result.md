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
harder once and piloted again. The user then changed what follows after that: an older model, not a write-up.

**What it doesn't show:** three tasks can't say how these models do on other conventions, and 10 attempts at one task
aren't independent evidence.

# Pilot result, round 2 (2026-12-24)

120 calls on six harder tasks, $1.24. All replies ended normally and none was unusable. Within each model and task, all 10
programs are different.

| Task | Haiku 5.5 right | Sonnet 5.5 right |
|---|---|---|
| `invoice_run` | 10 of 10 | 10 of 10 |
| `loan_schedule` | 10 of 10 | 10 of 10 |
| `shift_pay` | 10 of 10 | 10 of 10 |
| `cohort_retention` | 10 of 10 | 9 of 10 |
| `sensor_rollup` | 10 of 10 | 10 of 10 |
| `season_table` | 10 of 10 | 10 of 10 |

**The one wrong solution** (`cohort_retention`, Sonnet, attempt 08) lists the weeks with `range(first, last + 1)` over day
numbers, so it steps by a day instead of a week. It is wrong on 1,592 of 3,000 truth inputs. Its Sunday weeks, 24-hour days
and other rules are right. Proposed label: another logic mistake, not a convention mistake.

**Is the truth check blind?** Each task's tests break every rule in a copy of the reference, and each break changes the
answer on at least 60 truth inputs.

**By the rule:** 0 distinct convention mistakes over 6 tasks is fewer than 1 per task, so an older model comes next.
