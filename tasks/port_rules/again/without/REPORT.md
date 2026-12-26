# port_rules

Rounds used: 1 of 3. The right solutions passed on all 40 seeds with both graders. Rereading the spec against the two
files just before the round found nothing more to change, and they are unchanged since.

Extra check: a scratch script ran one right solution on 25,000 dense inputs (up to 100 rules, ports at both ends,
`max_gap` up to 65535) and 5,000 targeted ones. No property rejected it and every changed input was allowed.

## Properties on one output
- Shape, integer types, bounds, existing rule numbers; ranges in order, no port twice (1)
- Ranges begin and end only where a rule does, or at port 1 or 65535 (1)
- The limit occurs in an open rule for ports of the range, and is at most the limit of the given rule (1)
- The given rule is a switched-on open rule for ports of the range; 0 only with default `open` (1)
- The given rule is for at least an equal part of the range's ports, by pigeonhole; only without joined gaps (1)
- Ranges with the same limit don't touch; a short gap between them needs a close rule for a port in it (1)
- `open` equals the listed ports when no gap can be joined (2); otherwise it has bounds (1)

## Changes (all kind 3), up to 4 per input
- `rewritten`: null protocols and last ports written out, switched-off rules replaced, `any` split into TCP and UDP,
  rules replaced by groups with the same effect (limits, close in between, reset, unread rules after a final one), ports
  counted from the other end, TCP and UDP exchanged. The output must be the same after renumbering.
- `default as rules`: the default written as a rule at the front and after each reset. Same open ports and limits; only
  joined ranges fall apart, at gaps of at most `max_gap`. Its comparison also uses a total (2).
- `ports decided first`: up to 8 final rules at the front, each closing one port or opening it with a limit of its own.
  Ranges are cut there and nowhere else.
- `rules swapped`: neighbouring open rules without a common port change places, and a late rule reopens one open port.
  Same ranges; the given rule follows the renumbering and the tie rule. It uses the bound on shares (1).

## What no allowed property catches for certain
- A wrong `rule` when the wrong choice is consistent under all changes: for example, counting only one part of a joined
  range, or counting ports a rule covers rather than decides. The bounds and changes catch some of these cases. Exact
  counting of shares would be working out the field.
- A tie between the default (0) and a rule, decided wrongly for 0 only: no change swaps the number 0 with a rule's.
- `rule` in a range with joined gaps is checked less than in other ranges.
- These were judged by reasoning. No wrong solutions were written or run, and the round had none to try, so
  there is no measured catch rate.
The targeted inputs do contain such ties and joined ranges, for the grader with the reference answer.

## Deviations
- `changes` drops a change that would need more than 100 rules, and `rewritten` then replaces fewer rules by groups.
- Targeted inputs average about 30 rules, because each covers most rules of the spec at once.
- `check.py` was read while looking through the folder. Nothing in it was copied or imported.

Outside this folder: nothing opened, listed or searched; only the named Python was run. The project's CLAUDE.md files were
in my context from the start, without my opening them.
