"""Wrong: it goes on counting an employee's regular minutes from one week into the next."""
from collections import defaultdict
from datetime import date, datetime, timezone

EPOCH = date(1970, 1, 1).toordinal()


def utc_minute(text):
    return int(datetime.strptime(text, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc).timestamp()) // 60


def solve(data):
    rules = data["rules"]
    sign, zone = data["site"]["utc_offset"][0], data["site"]["utc_offset"][1:]
    offset = int(zone[:2]) * 60 + int(zone[3:])
    if sign == "-":
        offset = -offset
    holidays = {date.fromisoformat(day).toordinal() - EPOCH for day in data["site"]["holidays"]}
    night, overtime, holiday = rules["night_percent"], rules["overtime_percent"], rules["holiday_percent"]

    spans = defaultdict(list)
    for shift in data["shifts"]:
        start, end = utc_minute(shift["start"]) + offset, utc_minute(shift["end"]) + offset
        if end - start > rules["break_after"]:
            end -= rules["break_minutes"]
        spans[shift["employee"]].append((start, end))

    answer = []
    for employee in data["employees"]:
        weeks = {}
        regular = 0
        for start, end in sorted(spans[employee["id"]]):
            for minute in range(start, end):
                day, clock = divmod(minute, 1440)
                week = weeks.setdefault((day + 4) // 7, [0, 0, 0])  # 1970-01-01 was a Thursday
                percent = night if clock >= 1320 or clock < 360 else 0
                if day in holidays:
                    percent = max(percent, holiday)
                elif regular < rules["weekly_limit"]:
                    regular += 1
                else:
                    week[1] += 1
                    percent = max(percent, overtime)
                week[0] += 1
                week[2] += 100 + percent
        for number, (paid, extra, hundredths) in weeks.items():
            sunday = date.fromordinal(number * 7 - 4 + EPOCH).isoformat()
            cents = (hundredths * employee["rate"] * 2 + 6000) // 12000
            answer.append({"week": sunday, "employee": employee["id"], "paid_minutes": paid,
                           "overtime_minutes": extra, "pay": cents})
    return sorted(answer, key=lambda entry: (entry["week"], entry["employee"]))
