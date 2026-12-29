"""Made-up programs with the slip of the gap in shift_pay: the reference, with pay that is added up from pieces that are not exact."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from math import floor


def _solve(data, pay_of):
    """The reference, but the pay of a week is pay_of([(minutes, percent), ...], rate)."""
    site, rules = data["site"], data["rules"]
    hours, minutes = int(site["utc_offset"][1:3]), int(site["utc_offset"][4:6])
    offset = timedelta(hours=hours, minutes=minutes) * (-1 if site["utc_offset"][0] == "-" else 1)
    holidays = {date.fromisoformat(day) for day in site["holidays"]}
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    weeks = {}  # (week, employee): [paid minutes, overtime minutes, pieces, minutes used of the limit]
    for shift in sorted(data["shifts"], key=lambda shift: shift["start"]):
        start = datetime.strptime(shift["start"], "%Y-%m-%dT%H:%MZ") + offset
        end = datetime.strptime(shift["end"], "%Y-%m-%dT%H:%MZ") + offset
        if end - start > timedelta(minutes=rules["break_after"]):
            end -= timedelta(minutes=rules["break_minutes"])
        while start < end:
            day = start.date()
            midnight = datetime.combine(day, time())
            stop = min([end] + [cut for cut in (midnight + timedelta(hours=hour) for hour in (6, 22, 24)) if cut > start])
            night, holiday = start.hour < 6 or start.hour >= 22, day in holidays
            week = weeks.setdefault((day - timedelta(days=day.isoweekday() % 7), shift["employee"]), [0, 0, [], 0])
            left = rules["weekly_limit"] - week[3]
            overtime = not holiday and left <= 0
            if not holiday and not overtime:
                stop = min(stop, start + timedelta(minutes=left))
            length = (stop - start) // timedelta(minutes=1)
            percent = max(night * rules["night_percent"], overtime * rules["overtime_percent"], holiday * rules["holiday_percent"])
            week[0] += length
            week[1] += length if overtime else 0
            week[2].append((length, percent))
            week[3] += 0 if holiday else length
            start = stop
    return [{"week": sunday.isoformat(), "employee": employee, "paid_minutes": paid, "overtime_minutes": overtime,
             "pay": pay_of(pieces, rates[employee])}
            for (sunday, employee), (paid, overtime, pieces, _) in sorted(weeks.items())]


def float_pieces(data):
    return _solve(data, lambda pieces, rate: floor(sum(minutes * rate * (100 + percent) / 6000 for minutes, percent in pieces) + 0.5))


def float_minute_rate(data):
    return _solve(data, lambda pieces, rate: floor(sum(minutes * (rate / 60) * (1 + percent / 100) for minutes, percent in pieces) + 0.5))


def float_base_and_extra(data):
    def pay_of(pieces, rate):
        base = sum(minutes * rate / 60 for minutes, _ in pieces)
        return floor(base + sum(minutes * rate / 60 * percent / 100 for minutes, percent in pieces) + 0.5)

    return _solve(data, pay_of)


def decimal_pieces(data):
    return _solve(data, lambda pieces, rate: floor(sum(Decimal(minutes * rate * (100 + percent)) / 6000 for minutes, percent in pieces)
                                                   + Decimal("0.5")))


def decimal_minute_rate(data):
    return _solve(data, lambda pieces, rate: floor(sum(Decimal(rate) / 60 * minutes * (100 + percent) / 100 for minutes, percent in pieces)
                                                   + Decimal("0.5")))


SLIPS = {"half_from_pieces": [float_pieces, float_minute_rate, float_base_and_extra, decimal_pieces, decimal_minute_rate]}
