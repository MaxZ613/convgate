"""Wrong: puts the break in the middle of the shift."""
from datetime import datetime, timedelta


def solve(data):
    rules = data["rules"]
    text = data["site"]["utc_offset"]
    offset = timedelta(hours=int(text[1:3]), minutes=int(text[4:6]))
    if text[0] == "-":
        offset = -offset
    sunday = datetime(1999, 1, 3)

    def site_minute(stamp):
        return (datetime.strptime(stamp, "%Y-%m-%dT%H:%MZ") + offset - sunday) // timedelta(minutes=1)

    holiday_minutes = set()
    for day in data["site"]["holidays"]:
        begins = (datetime.fromisoformat(day) - sunday) // timedelta(minutes=1)
        holiday_minutes.update(range(begins, begins + 1440))

    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    worked = {}
    for shift in data["shifts"]:
        minutes = range(site_minute(shift["start"]), site_minute(shift["end"]))
        if len(minutes) > rules["break_after"]:
            pause = (len(minutes) - rules["break_minutes"]) // 2
            minutes = [*minutes[:pause], *minutes[pause + rules["break_minutes"]:]]
        for minute in minutes:
            worked.setdefault((minute // 10080, shift["employee"]), []).append(minute)

    result = []
    for (week, employee), minutes in sorted(worked.items()):
        ordinary = sorted(minute for minute in minutes if minute not in holiday_minutes)
        overtime = set(ordinary[rules["weekly_limit"]:])

        def extra(minute):
            applies = [0]
            if not 6 <= minute // 60 % 24 < 22:
                applies.append(rules["night_percent"])
            if minute in overtime:
                applies.append(rules["overtime_percent"])
            if minute in holiday_minutes:
                applies.append(rules["holiday_percent"])
            return max(applies)

        amount = rates[employee] * sum(100 + extra(minute) for minute in minutes)
        result.append({
            "week": (sunday + timedelta(weeks=week)).date().isoformat(),
            "employee": employee,
            "paid_minutes": len(minutes),
            "overtime_minutes": len(overtime),
            "pay": (amount + 3000) // 6000,
        })
    return result
