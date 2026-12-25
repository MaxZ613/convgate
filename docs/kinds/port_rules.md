# Kinds of mistake: `port_rules`

From the spec alone. The order means nothing.

| Kind | Rule it breaks | What the mistake is |
|---|---|---|
| missing `to` | `null` means the port `from` only | The rule is applied to all ports from `from` on, or to none. |
| missing protocol | `null` takes the protocol of the rule before, switched on or not | It is read as `any`, or taken from the last rule that is switched on. |
| rule numbers | Switched-off rules have a number too | Rules are numbered after the switched-off ones are gone, or from 0. |
| which rule decides | The last rule read decides | The first rule that applies decides, or `close` always beats `open`. |
| final rules | After a `final` rule nothing more is read for its ports | `final` has no effect, or it stops reading for ports the rule doesn't apply to. |
| reset and decision | After a `reset` the port is as if no rule had applied | The port is closed, keeps its earlier decision, or counts as decided by the `reset` rule. |
| reset and limits | A `reset` cancels limits too | Limits of rules before the `reset` still hold. |
| lowest limit | The lowest limit of all `open` rules read holds | The limit is that of the deciding rule, or the highest one. |
| limits past a close | A `close` in between doesn't change the limit | Limits of rules before a `close` rule are forgotten when the port is opened again. |
| forming ranges | Neighbours with the same limit form one range, whichever rules decide | Ranges are split where the deciding rule changes, or joined although the limits differ. |
| size of a gap | At most `max_gap` ports between two ranges | The gap is measured a port off, so gaps of exactly `max_gap` ports stay or longer ones go. |
| gaps closed by a rule | Only gaps closed by `default` throughout are left out | A gap with ports closed by a rule is left out as well. |
| rule of a range | The rule that decides the most open ports, then the highest number | Another rule is given, such as the first, the last, or the lowest number among equals. |
| number of open ports | Closed ports in a listed range don't count | `open` is the sum of the lengths of the listed ranges. |
