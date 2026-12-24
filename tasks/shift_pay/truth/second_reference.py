"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Each employee's week is a strip of 10,080 bytes, one per minute. Shifts, nights, holidays and overtime are painted on it
as bits, and the pay comes from counting the bytes of each kind. The calendar is made by hand.
"""
from itertools import compress

MONTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
DAY, WEEK = 1440, 10080
PAID, NIGHT, HOLIDAY, OVERTIME = 1, 2, 4, 8


def _painter(bit, unless=0):
    """A table that adds `bit` to paid minutes, except those that have `unless`."""
    return bytes(kind | bit if kind & PAID and not kind & unless else kind for kind in range(256))


ADD_NIGHT, ADD_HOLIDAY, ADD_OVERTIME = _painter(NIGHT), _painter(HOLIDAY), _painter(OVERTIME, unless=HOLIDAY)
REGULAR = bytes(kind & PAID and not kind & HOLIDAY for kind in range(256))


def _day_number(text):
    """Days since Sunday 1999-12-26. 2000-01-01 was a Saturday. Every fourth year is a leap year here."""
    year, month, day = int(text[2:4]), int(text[5:7]), int(text[8:10])
    return 6 + year * 365 + (year + 3) // 4 + sum(MONTHS[: month - 1]) + (month > 2 and year % 4 == 0) + day - 1


def _day_name(number):
    """The date that has this day number; the first days may still be in 1999."""
    if number < 6:
        return f"1999-12-{26 + number}"
    year, left = 0, number - 6
    while left >= 365 + (year % 4 == 0):
        left -= 365 + (year % 4 == 0)
        year += 1
    month = 0
    while left >= MONTHS[month] + (month == 1 and year % 4 == 0):
        left -= MONTHS[month] + (month == 1 and year % 4 == 0)
        month += 1
    return f"{2000 + year}-{month + 1:02}-{left + 1:02}"


def reference(data):
    rules, zone = data["rules"], data["site"]["utc_offset"]
    ahead = int(zone[1:3]) * 60 + int(zone[4:]) if zone[0] == "+" else -int(zone[1:3]) * 60 - int(zone[4:])
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    holidays = [_day_number(day) for day in data["site"]["holidays"]]
    strips = {}
    for shift in data["shifts"]:
        first, last = (
            _day_number(text) * DAY + int(text[11:13]) * 60 + int(text[14:16]) + ahead
            for text in (shift["start"], shift["end"])
        )
        if last - first >= rules["break_after"] + 1:
            last -= rules["break_minutes"]
        for week in range(first // WEEK, (last - 1) // WEEK + 1):
            strip = strips.setdefault((week, shift["employee"]), bytearray(WEEK))
            low, high = max(first - week * WEEK, 0), min(last - week * WEEK, WEEK)
            strip[low:high] = bytes([PAID]) * (high - low)

    answer = []
    for week, employee in sorted(strips):
        strip = strips[week, employee]
        for number in holidays:
            if number // 7 == week:
                low = number % 7 * DAY
                strip[low:low + DAY] = strip[low:low + DAY].translate(ADD_HOLIDAY)
        regular = list(compress(range(WEEK), strip.translate(REGULAR)))
        if len(regular) > rules["weekly_limit"]:
            low = regular[rules["weekly_limit"]]
            strip[low:] = strip[low:].translate(ADD_OVERTIME)
        for low in range(0, WEEK, DAY):
            for begin, stop in ((low, low + 360), (low + 1320, low + DAY)):
                strip[begin:stop] = strip[begin:stop].translate(ADD_NIGHT)
        parts = 0  # of a cent, 6000 to the cent
        for kind in range(PAID, 16, 2):
            best = max(
                rules["night_percent"] if kind & NIGHT else 0,
                rules["holiday_percent"] if kind & HOLIDAY else 0,
                rules["overtime_percent"] if kind & OVERTIME else 0,
            )
            parts += strip.count(kind) * rates[employee] * (100 + best)
        answer.append({
            "week": _day_name(week * 7),
            "employee": employee,
            "paid_minutes": WEEK - strip.count(0),
            "overtime_minutes": sum(strip.count(kind) for kind in range(16) if kind & OVERTIME),
            "pay": (parts + 3000) // 6000,
        })
    return answer


def check(data, output):
    """Why `output` is wrong, or None."""
    def plain(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    wanted = reference(data)
    if not isinstance(output, list):
        return "not a list"
    if len(output) != len(wanted):
        return "wrong number of entries"
    for got, want in zip(output, wanted):
        if not isinstance(got, dict) or set(got) != set(want):
            return f"wrong shape for {want['employee']} in {want['week']}"
        if any(not isinstance(got[name], str) for name in ("week", "employee")):
            return "a name that is no text"
        if not all(plain(got[name]) for name in ("paid_minutes", "overtime_minutes", "pay")):
            return "a number that is no number"
        if got != want:
            return f"wrong entry for {want['employee']} in {want['week']}"
    return None
