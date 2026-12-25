"""Wrong: adds the offset to the local time instead of taking it off."""
from collections import defaultdict
from datetime import date, datetime, timedelta


def utc_day(at):
    moment = datetime.fromisoformat(at[:19])
    if at[19:] != "Z":
        shift = timedelta(hours=int(at[20:22]), minutes=int(at[23:25]))
        moment = moment + shift if at[19] == "+" else moment - shift
    return moment.date()


def solve(data):
    totals = defaultdict(int)
    for event in data["events"]:
        totals[utc_day(event["at"])] += event["value"]
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    return [[day.isoformat(), totals.get(day, 0)] for day in days]
