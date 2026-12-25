"""Wrong: takes every fourth year as a leap year, 1900 and 2100 included."""
def month_length(year, month):
    if month == 2:
        return 29 if year % 4 == 0 else 28
    return 30 if month in (4, 6, 9, 11) else 31


def day_after(year, month, day):
    if day < month_length(year, month):
        return year, month, day + 1
    return (year, month + 1, 1) if month < 12 else (year + 1, 1, 1)


def day_before(year, month, day):
    if day > 1:
        return year, month, day - 1
    year, month = (year, month - 1) if month > 1 else (year - 1, 12)
    return year, month, month_length(year, month)


def parts(text):
    return int(text[:4]), int(text[5:7]), int(text[8:10])


def utc_day(at):
    day = parts(at)
    minute = int(at[11:13]) * 60 + int(at[14:16])
    if at[19] != "Z":
        offset = int(at[20:22]) * 60 + int(at[23:25])
        minute += offset if at[19] == "-" else -offset
    if minute < 0:
        return day_before(*day)
    if minute >= 1440:
        return day_after(*day)
    return day


def solve(data):
    totals = {}
    for event in data["events"]:
        day = utc_day(event["at"])
        totals[day] = totals.get(day, 0) + event["value"]
    answer = []
    day, last = parts(data["first_day"]), parts(data["last_day"])
    while day <= last:
        answer.append(["%04d-%02d-%02d" % day, totals.get(day, 0)])
        day = day_after(*day)
    return answer
