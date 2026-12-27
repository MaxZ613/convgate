# port_rules: report

Rounds used: 1 of 3. The reread before it found nothing more to change, so I stopped there. Both right solutions pass
on all 40 seeds, for both graders, and on the plain random inputs. A scratch script (`scratch/stress.py`) also ran them and
all properties on 12,000 targeted, 12,000 dense (up to 100 rules on 12 ports) and 3,000 random inputs: no false rejection and
no changed input that isn't allowed.

## `targeted_inputs.py`
Touching blocks of ports, with a run of mostly open rules that share a limit, gaps of about `max_gap`, and overlays. Of 4,000
inputs (`scratch/look.py`), 31% have a gap left out, 22% a gap of exactly `max_gap` and 17% one of `max_gap` + 1 (default
close, same limit on both sides), 30% a tie for the rule of a range.

## `properties.py`
Each generated input gets up to 3 changed ones: `rewritten`, `appended`, and either `gap` or `default`.

`check`
- Kind 1: keys and types; order, no overlap, port bounds; ends of ranges are ends of rules; with default close they lie in
  open rules; limit and rule number occur in a fitting rule; limit not above that of the rule given; 0 only with default open
  and no limit; touching ranges with one limit are joined; a short gap that stays has a close rule on it; bounds on `open`.
- Kind 2: `open` equals the ports listed, or is less only where a gap may be left out.

`rewritten` (kind 3, a random mix of steps with no effect except on numbers; the name carries the expected renumbering)
- a rule put before one that overrules it; a rule after a final one for the same ports; a new or altered switched-off rule;
  a rule listed twice; a rule stretched over ports where it is overruled or not read; two independent neighbours swapped;
  `any` as two rules; a rule cut in two; default open written as a first rule; `final` where nothing follows; null written
  out or put in; ports mirrored; TCP and UDP exchanged; limits replaced in the same order.

`appended` (kind 3): one more rule at the end. Ports it isn't read for stay; the others are opened (lowest of old and new
limit), closed (and in no range) or reset to the default. It is the rule given for ranges it decides fully.

`default` (kind 3): the other default. Ports decided by rules keep their state and limit.

`gap` (kinds 2 and 3): another `max_gap`, or default close written as a first rule. `open` stays, ranges only join whole, and
only over gaps between the two values.

## What no allowed property catches, or only in part
- Which rule decides the most ports isn't checked directly, as that would work out the field. It is only seen through
  changes: swaps, stretches, gaps, appended rules. A wrong choice that moves along with all of them gets through.
- The same goes for any misreading that treats an input and its changes alike and breaks no fact.
- An answer doesn't say which ports inside a range are closed, so the point by point comparison skips them.

## Deviations and points for the reviewer
- `compare` gets its details (renumbering, mirror, limits) through the name of the change, as JSON.
- The properties replace `protocol` null by the protocol meant, to know which rules are for which protocol.
- When a new last rule is read for a port that was open, the spec fixes its new limit: lowest of old and new. I count this as
  kind 3, a directly stated effect.
- No wrong solution was written or run, so how much is caught is not measured here.

Nothing outside this folder was opened, listed or searched, and nothing outside was seen by accident, apart from the project's
and user's CLAUDE.md, which were loaded into my context at the start.
