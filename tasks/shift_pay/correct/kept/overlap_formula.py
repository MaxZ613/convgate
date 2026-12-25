"""Splits work by day and counts night minutes with a formula; pay is a sum over kinds of minutes."""
from collections import Counter
from datetime import date

DAY = 24 * 60


def night_before(clock):
    """Night minutes between 00:00 and this minute of the day."""
    return min(clock, 6 * 60) + max(0, clock - 22 * 60)


def utc_minute(text):
    day, clock = text.rstrip("Z").split("T")
    return date.fromisoformat(day).toordinal() * DAY + int(clock[:2]) * 60 + int(clock[3:])


def solve(data):
    rules = data["rules"]
    limit = rules["weekly_limit"]
    offset = data["site"]["utc_offset"]
    move = int(offset[0] + "1") * (int(offset[1:3]) * 60 + int(offset[4:]))
    holidays = [date.fromisoformat(day).toordinal() for day in data["site"]["holidays"]]
    rate = {employee["id"]: employee["rate"] for employee in data["employees"]}

    extra = {"plain": 0, "overtime": rules["overtime_percent"], "holiday": rules["holiday_percent"]}
    percent = {}
    for kind, value in extra.items():
        percent["day", kind] = value
        percent["night", kind] = max(value, rules["night_percent"])

    minutes = {}  # (Sunday, employee): how many minutes of each kind
    for shift in sorted(data["shifts"], key=lambda s: s["start"]):
        begin, end = utc_minute(shift["start"]) + move, utc_minute(shift["end"]) + move
        if end - begin > rules["break_after"]:
            end -= rules["break_minutes"]
        for day in range(begin // DAY, (end - 1) // DAY + 1):
            low = max(begin - day * DAY, 0)
            high = min(end - day * DAY, DAY)
            # The ordinal of a Sunday is divisible by 7.
            tally = minutes.setdefault((day - day % 7, shift["employee"]), Counter())
            if day in holidays:
                spans = [(low, high, "holiday")]
            else:
                used = sum(count for (_, kind), count in tally.items() if kind != "holiday")
                turn = min(high, low + max(0, limit - used))
                spans = [(low, turn, "plain"), (turn, high, "overtime")]
            for a, b, kind in spans:
                dark = night_before(b) - night_before(a)
                tally["night", kind] += dark
                tally["day", kind] += b - a - dark

    output = []
    for sunday, employee in sorted(minutes):
        tally = minutes[sunday, employee]
        amount = sum(count * (100 + percent[kind]) for kind, count in tally.items()) * rate[employee]
        cents, rest = divmod(amount, 6000)
        output.append({
            "week": date.fromordinal(sunday).isoformat(),
            "employee": employee,
            "paid_minutes": tally.total(),
            "overtime_minutes": tally["day", "overtime"] + tally["night", "overtime"],
            "pay": cents + (1 if rest >= 3000 else 0),
        })
    return output
