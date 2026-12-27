# shift_pay

Rounds used: 2 of 3. Round 2 followed a fix in `targeted_inputs.py`: a shift near the end of 2099 could have left the allowed
years. Both right solutions pass all 40 seeds at every size in both rounds. The folder has no wrong solutions, so a round
says nothing about what the grader catches.

## Properties

`check`
- Kind 1: shape, keys, whole numbers; order by week and id, no repeats; the week is a Sunday in which the employee clocked time.
- Kind 1: paid minutes from 1 to the minutes clocked in that week; at most 60 unpaid minutes per shift touching the week.
- Kind 1: overtime from 0 to max(0, paid - weekly_limit).
- Kind 1: pay between plain rate plus overtime_percent on the overtime minutes, and all minutes at the highest percentage,
  with one cent of slack.

`changes` / `compare` (three changed inputs for each generated one)
- `rewritten`, kind 3, no effect but the week's name: new order; other offset with times moved against it; whole weeks later or
  earlier; breaks cut off and paid time cut into touching shifts of at most break_after; holidays without paid work; an
  employee without shifts.
- `all extra`, kind 3: limit 0, overtime and holidays at 200 percent, some weeks all holidays and no other holidays, new
  rates. Paid minutes stay, overtime is all or nothing, every minute earns 200 percent extra once, half cents go up.
- `more work`, kind 3: one short shift more for an employee's week, at its end or on a holiday, often touching 00:00, 06:00
  or 22:00. Checks the growth of paid minutes, overtime and pay; every other entry stays.

## For the reviewer

- `all extra` fixes overtime and pay of the changed input, computed from the paid minutes in the output. It relies on the
  exception for a change whose whole effect the spec states. If struck, half-cent rounding and an overtime limit that is off by
  one minute are no longer caught reliably.
- `rewritten` applies the break rule to the input to know where a break begins.
- `more work` uses the night hours and "highest percentage" for the added minutes only.

## What no allowed property catches reliably

- When overtime begins inside a week, the exact overtime of a week that also has holiday work is only bounded.
- An error that depends on rare values and is the same before and after each change, such as pay off by under one cent
  in `more work`, where rounding leaves a cent of slack.
- A wrong paid total that is the same in all rewritings and stays within the bounds.

## Checks and deviations

- Also ran both right solutions on 1200 scratch inputs across the allowed ranges (years 2000 and 2099, extreme offsets, 100
  shifts, 50 holidays) and on 401 targeted ones; no rejections. All changed inputs from 4000 targeted ones were allowed.
- A round takes about 3 minutes, not one. Making inputs and changes takes about 1 ms per generated input; most of the time is
  spent running the solutions.
- No wrong solutions were written or run. `check.py` was read, as the brief allows, but not imported or copied.
- Nothing outside this folder was opened, apart from running the Python named in the brief. The project's CLAUDE.md was in
  my context from the start; it describes the experiment, but shows no wrong solutions.
