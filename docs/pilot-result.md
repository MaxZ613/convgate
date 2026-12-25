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

# Pilot result, round 3 (2026-12-24)

60 calls to `claude-haiku-4-5-20251001` on the six harder tasks, without thinking, $0.54. All replies ended normally and
none was unusable. **8 of 60 are right.**

| Task | Right | Convention mistakes confirmed (each counted once) |
|---|---|---|
| `invoice_run` | 0 of 10 | whole-cent amounts rounded to 0.01 of a cent, then cut off (discounts and tax) |
| `loan_schedule` | 0 of 10 | interest days from the payment date, not the due date; the same 0.01 rounding; last payment doesn't take the rest; interest added to the balance |
| `shift_pay` | 0 of 10 | employees ordered by id length first; holiday taken from the day a piece starts; break rule applied per week; night extra lost when overtime applies |
| `cohort_retention` | 6 of 10 | events tied with the start not counted as returns; users retained on days they weren't observed; empty cohorts left out |
| `sensor_rollup` | 2 of 10 | no limit on filling; a gap over the limit not filled at all |
| `season_table` | 0 of 10 | tied places not added up; more disqualifications than `best` handled wrongly |

**How they were confirmed:** by the definition in `rules.md` section 4. `tools/pilot_repairs.py` changes one thing in a copy
of an attempt and reruns truth. All 22 repairs fix failures, and 7 make the solution fully right. One of the 22
(`season_table` 04, a sort reversed twice) is a logic mistake. Several others are two views of the same bug, so the table
holds 16. Some solutions simply crash, for instance by comparing `None` with a number.

**What was not done:** 17 of the 52 wrong solutions were read in full, and the loan ones also by searching for the same
lines. So 16 is a lower bound, and the labels are proposals: the user hasn't checked any yet.

**By the rule:** at least 16 distinct convention mistakes over 6 tasks is more than 1 per task (at least 1 in every task),
so the study goes on, with claims limited to this model.

**Known risks for the main study**
- Many of these solutions fail on most truth inputs. Such mistakes may be caught by every grader, which would leave
  nothing to compare. No grader was run on pilot attempts, as the protocol says, so this is not known.
- The 0.01 rounding turned up in both money tasks. New tasks shouldn't lean on money, or one habit fills set C.
- The model is legacy: the docs promise it only until 2026-10-15, which has passed, with at least 60 days' notice before
  it goes.
- It differs from the newer models in age and in not thinking, so the gap can't be put down to either alone.
