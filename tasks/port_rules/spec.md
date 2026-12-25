# Port rules

A gateway decides by a list of rules which ports are open. This function works out the result: for TCP and for UDP, a
short list of the ranges of open ports, with the connection limit of each range and the rule behind it.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write files.

## Input

    {"rules": [{"enabled": bool, "protocol": "tcp", "udp", "any" or null, "from": int, "to": int or null,
                "action": "open", "close" or "reset", "limit": int or null, "final": bool}, ...],
     "default": "open" or "close",
     "max_gap": int}

| Field | Meaning |
|---|---|
| `enabled` | `false` if the rule is switched off |
| `protocol` | the protocol the rule is for; `any` stands for both TCP and UDP |
| `from`, `to` | the ports the rule is for |
| `action` | what the rule does |
| `limit` | the highest number of connections per port, `null` for no limit; always `null` unless `action` is `open` |
| `final` | `true` if no further rules are read after this one |
| `default` | what happens to a port that no rule decides |
| `max_gap` | the largest gap that the list of open ranges leaves out |

`rules` may be empty. Rules are numbered 1, 2, 3 and so on in the order in which they are listed. Rules that are
switched off have a number too.

Sizes: at most 100 rules. Ports run from 1 to 65535. Limits run from 1 to 1,000,000, `max_gap` from 0 to 65535. `to`
is never below `from`.

## What a rule applies to

A rule applies to all ports from `from` to `to`, both included. If `to` is `null`, it applies to the port `from` only.

If `protocol` is `null`, the rule is for the same protocol as the rule listed just before it, whether or not that rule
is switched on. If that one is `null` too, the same holds for it in turn. If there is no rule before it, `null` means
`any`.

Rules that are switched off do nothing else.

## Which rule decides

For each protocol and port, the rules that apply are read in the order in which they are listed. Each `open` or
`close` rule replaces the decision of the rules read before it, so the last one read decides. After a rule with
`final` set to `true` that applies to the port, no further rules are read for that port.

A `reset` rule cancels everything the rules read before it have done for the port, limits included. The port is then
as if none of them had applied.

A port that no rule decides is open or closed as `default` says.

## Limits

The limit of an open port is the lowest limit of all `open` rules read for that port, not only of the rule that
decides. A `close` rule read in between doesn't change this. Rules without a limit are left out, and if no rule read
has a limit, the port has none.

## Ranges

Neighbouring open ports of the same protocol with the same limit form one range, whichever rules decide them. Having
no limit counts as a limit of its own here. Open ports with different limits are never in the same range.

Short gaps are left out of the list. If two ranges with the same limit follow each other, and there are at most
`max_gap` ports between them, all of them closed by `default` and none by a rule, the two are listed as one range that
includes the ports between them. Each gap is judged on its own, so a range can be joined on both sides.

The rule given for a range is the one that decides the most open ports in it. If several rules decide equally many, it
is the one with the highest number. Open ports that no rule decides count for the default, which has the number 0.

## Output

    {"tcp": {"open": int, "ranges": [{"from": int, "to": int, "limit": int or null, "rule": int}, ...]},
     "udp": {"open": int, "ranges": [...]}}

- `tcp` and `udp` have the same form.
- `open` is the number of open ports of the protocol. Closed ports inside a listed range don't count.
- `ranges` lists the ranges of open ports from the lowest port to the highest. `from` and `to` are the first and the
  last port of the range. The list is empty if no port is open.
- `limit` is `null` if the ports in the range have no limit.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
