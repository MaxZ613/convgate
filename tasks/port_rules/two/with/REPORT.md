# port_rules

Rounds used: 1 of 3. The tool counts the task as done. The files are unchanged since that round.

## Seeds of 40 on which a bug gets past

| Bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| final_rules | 0 | 0 | 0 | 0 |
| missing_protocol | 0 | 0 | 0 | 0 |
| missing_to | 0 | 0 | 0 | 0 |
| number_of_open_ports | 6 | 0 | 11 | 0 |
| reset_and_decision | 7 | 0 | 7 | 0 |
| rule_numbers | 0 | 0 | 0 | 0 |
| size_of_a_gap | 10 | 0 | 10 | 0 |

At 50 inputs only reset_and_decision gets past, on 2 seeds, for both graders. Both right solutions pass on 40 of 40 seeds at every size.

## Properties

- Kind 1: exact shape and integers; ranges in order and apart; touching ranges have different limits; no ranges exactly when
  `open` is 0; bounds on `open` and on the closed ports inside ranges; ranges begin and end where a rule does; a range's rule is
  0 (open default, no limit) or an active open rule touching it; its limit occurs in such a rule and is no higher than its own
  rule's; a short gap, or any gap with an open default, touches a close rule.
- Kind 2: `open` equals the length of the ranges if `max_gap` is 0 or the default is open.
- Kind 3, changes that keep the answer or shift it in a known way:
  - rewritten: null and explicit `to` and `protocol` exchanged, contents of switched-off rules changed, `any` split in two, a rule
    doubled, effects cancelled by a reset, a final reset on an unused port, a switched-off rule added. Only numbers change.
  - mirrored: ports mirrored, TCP and UDP exchanged, all limits raised equally.
  - reopened: all ports closed and opened again at the end. Open ports keep their limits.
  - default as a rule: a first rule that does what the default does (not with resets).
  - other max_gap: same open ports, only gaps between the two sizes appear or disappear.
- Kind 3, final rules added in front that settle a small stretch, everything outside unchanged: two rules side by side; limits;
  beside the default; pieces with gaps.

Each generated input usually gives 4 changed ones, so 20 inputs are about 4 generated ones.

## For the reviewer

The four "added" changes know the full answer for the small stretch they add (from the template, never from the input's
own rules). I count them as kind 3, an added item whose whole effect the spec states. They are the most likely to be disputed. Each has its
own name and function, so each can be struck alone.

## What no allowed property could catch

Nothing in set A. In general, the rule given for a range in the original input is only bounded. Whether it really decides the
most ports is tested only through the changes.

## Deviations and things seen

- One extra script, `scratch/stress.py`: both right solutions on 6,500 further inputs, extreme ones included, and their changes. No
  property failed and no changed input was disallowed. No wrong solution was run outside the round.
- I opened nothing outside this folder. My session did load the repository's CLAUDE.md by itself, which describes the
  experiment in general (that sets B and C and kept-aside solutions exist, not what is in them). One long command output was
  also saved by the harness outside this folder; I did not open that copy.
- I read `check.py` and all of set A's differences to a right solution, or their first lines, as the brief allows.
