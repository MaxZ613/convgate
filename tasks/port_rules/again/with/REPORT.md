# port_rules

**Rounds used:** 1 of 3. The round ended "done": at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders,
and both right solutions pass on all 40. Nothing in the two files was changed after it.

## Bugs that still get past (of 40 seeds)

| Bug | targeted at 5 / 20 / 50 / 200 | hardened at 5 / 20 / 50 / 200 |
|---|---|---|
| final_rules | 2 / 0 / 0 / 0 | 5 / 0 / 0 / 0 |
| missing_protocol | 19 / 3 / 0 / 0 | 20 / 4 / 0 / 0 |
| missing_to | 1 / 0 / 0 / 0 | 1 / 0 / 0 / 0 |
| number_of_open_ports | 14 / 0 / 0 / 0 | 16 / 0 / 0 / 0 |
| reset_and_decision | 30 / 10 / 0 / 0 | 30 / 10 / 0 / 0 |
| rule_numbers | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| size_of_a_gap | 14 / 0 / 0 / 0 | 15 / 0 / 0 / 0 |

## Properties

One output (`check`):
- Kind 1: shape; ranges in order, without overlap, within 1 to 65535; touching ranges have different limits; a limit occurs
  in an open rule; a range's rule is 0 (only with default `open`) or an enabled open rule that touches the range and could be
  for the protocol; the limit is at most that rule's limit; bounds on `open`.
- Kind 2: `open` equals the listed ports when `max_gap` is 0 or the default is `open`.

Changed inputs (`changes`, `compare`), all kind 3, up to 4 for each generated input:
- `rewritten`: same meaning, other writing: null protocols and ends written out or the reverse, `any` as a TCP and a UDP rule,
  rules added that must have no effect (switched off, replaced, cancelled by a reset, after a final rule, reset at the front).
  The answer stays, with new rule numbers.
- `groups`: small groups of rules on ports no rule touches, too far away to be joined. Each adds what one sentence of the spec
  says; the rest stays.
- `moved`: ports mirrored, shifted or stretched (with `max_gap`), TCP and UDP swapped. The ranges follow.
- `closed`: a close rule for 1 to 4 ports at the end. No range holds those ports if no rule is final, other ranges stay.
- `no-gaps`: `max_gap` set to 0. `open` stays, joined ranges are made of whole ranges.

## What no allowed property could catch

Nothing in set A. Known weak spots of the hardened grader:
- Ties between rules, and which rule has the most ports, are pinned only by `groups`. That needs untouched ports, so on inputs
  whose rules cover nearly all ports, or with a very large `max_gap`, only the relative properties are left.
- `groups` is the property a reviewer is most likely to question: the expected ranges of each group are written down, as the
  stated effect of the added rules. If it is struck, exact gap sizes are still tested by `moved` when it stretches the ports,
  but ties and most ports are hardly tested.

## Deviations

None from the brief. A script in `scratch/` ran only the two right solutions against the properties, on 4,500 further inputs
(targeted, plain random, and edge cases such as 0 or 100 rules): no rejection, every changed input allowed. `check.py` and set A were read, not
copied, and set A was run only by the tool's round.

## Outside this folder

I opened, listed and searched nothing outside it. One long command output was cut off and saved by the agent software in its own
folder; I didn't open that file and read the files again here in parts.
