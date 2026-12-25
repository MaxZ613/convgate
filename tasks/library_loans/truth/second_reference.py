"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Dates become day numbers. The sorted list of all open days answers every question about closed days by position, and the
suspensions are found by crossing out days on a calendar.
"""
import json
from bisect import bisect_left, bisect_right
from datetime import date


def _number(text):
    return date.fromisoformat(text).toordinal()


def _text(number):
    return date.fromordinal(number).isoformat()


def _open_days(data):
    named = [data["today"], *data["closed_dates"], *data["open_dates"]]
    named += [loan[key] for loan in data["loans"] for key in ("borrowed", "returned") if loan[key]]
    span = range(min(map(_number, named)) - 1, max(map(_number, named)) + 400)
    weekly = {day for day in span if (day - 1) % 7 + 1 not in data["closed_weekdays"]}  # day number 1 is a Monday
    return sorted((weekly - set(map(_number, data["closed_dates"]))) | set(map(_number, data["open_dates"])))


def reference(data):
    days = _open_days(data)

    def settle(number):
        return days[bisect_left(days, number)]

    entries, suspensions = [], {}
    for loan in data["loans"]:
        kind = data["kinds"][loan["kind"]]
        dues = [settle(_number(loan["borrowed"]) + kind["days"] - 1)]  # one more for each renewal granted
        blocked_from = _number(loan["reserved"]) + 1 if loan["reserved"] else float("inf")
        waiting = {_number(text) for text in loan["requests"]}
        while waiting and len(dues) <= kind["max_renewals"]:
            request = min(waiting)
            waiting.remove(request)
            if request <= dues[-1] and request < blocked_from:
                dues.append(max(dues[-1], settle(request + kind["renewal_days"] - 1)))

        end = settle(_number(loan["returned"])) if loan["returned"] else _number(data["today"])
        overdue = max(0, bisect_right(days, end) - bisect_right(days, dues[-1]))
        overdue *= overdue > data["grace"]
        entries.append({"due": _text(dues[-1]), "renewals": len(dues) - 1, "overdue": overdue})
        if loan["returned"] and overdue:
            suspensions.setdefault(loan["member"], []).append((end, overdue))

    last_days = {}
    for member, some in suspensions.items():
        taken = set()
        for end, length in sorted(some):
            day = end
            for _ in range(length):
                day += 1
                while day in taken:
                    day += 1
                taken.add(day)
        last_days[member] = max(taken)
    names = sorted(last_days)
    names.sort(key=last_days.get, reverse=True)  # a stable sort, also in reverse
    return {"loans": entries, "suspended": [{"member": name, "until": _text(last_days[name])} for name in names]}


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
