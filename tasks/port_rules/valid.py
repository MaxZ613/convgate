"""Why spec.md does not allow an input, written from the spec alone."""

RULE = {"enabled", "protocol", "from", "to", "action", "limit", "final"}


def problem(data):
    """The first broken promise as text, or None if the input is allowed."""
    if not isinstance(data, dict) or set(data) != {"rules", "default", "max_gap"}:
        return "the input needs exactly the keys rules, default and max_gap"
    if data["default"] not in ("open", "close"):
        return "default must be open or close"
    if not _whole(data["max_gap"], 0, 65535):
        return "max_gap must be a whole number from 0 to 65535"
    if not isinstance(data["rules"], list) or len(data["rules"]) > 100:
        return "rules must be a list of at most 100"
    for number, rule in enumerate(data["rules"], 1):
        reason = _rule_problem(rule)
        if reason:
            return f"rule {number}: {reason}"
    return None


def _rule_problem(rule):
    if not isinstance(rule, dict) or set(rule) != RULE:
        return "a rule needs exactly the keys " + ", ".join(sorted(RULE))
    if not isinstance(rule["enabled"], bool) or not isinstance(rule["final"], bool):
        return "enabled and final must be true or false"
    if rule["protocol"] not in ("tcp", "udp", "any", None):
        return "protocol must be tcp, udp, any or null"
    if not _whole(rule["from"], 1, 65535):
        return "from must be a port from 1 to 65535"
    if rule["to"] is not None and not _whole(rule["to"], rule["from"], 65535):
        return "to must be null or a port from `from` to 65535"
    if rule["action"] not in ("open", "close", "reset"):
        return "action must be open, close or reset"
    if rule["limit"] is not None:
        if rule["action"] != "open":
            return "only an open rule can have a limit"
        if not _whole(rule["limit"], 1, 1_000_000):
            return "limit must be null or a whole number from 1 to 1,000,000"
    return None


def _whole(value, low, high):
    return type(value) is int and low <= value <= high
