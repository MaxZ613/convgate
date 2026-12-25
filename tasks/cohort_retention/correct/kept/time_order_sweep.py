"""One sweep over all events in time order with a small state per user, times read by hand."""
from datetime import date


def minutes_of(offset):
    size = int(offset[1:3]) * 60 + int(offset[4:6])
    return size if offset[0] == "+" else -size


def utc_seconds(text):
    day = date(int(text[:4]), int(text[5:7]), int(text[8:10])).toordinal()
    clock = int(text[11:13]) * 3600 + int(text[14:16]) * 60 + int(text[17:19])
    return day * 86400 + clock - minutes_of(text[19:]) * 60


class User:
    def __init__(self, offset):
        self.offset = minutes_of(offset) * 60
        self.start = None
        self.end = None
        self.days = set()

    def week(self):
        """The ordinal of the Sunday; Sundays have ordinals divisible by 7."""
        day = (self.start + self.offset) // 86400
        return day - day % 7


def solve(data):
    users = {user["id"]: User(user["utc_offset"]) for user in data["users"]}
    last_moment = utc_seconds(data["observed_until"])
    timeline = []
    for event in data["events"]:
        closes = event["type"] in data["closing_types"]
        if closes or event["type"] in data["activity_types"]:
            # At the same moment closing comes first, because it makes the activity void.
            timeline.append((utc_seconds(event["at"]), 0 if closes else 1, event["user"]))

    for at, rank, name in sorted(timeline):
        user = users[name]
        if at >= last_moment:
            break
        if user.end is not None:
            continue
        if rank == 0:
            user.end = at
        elif user.start is None:
            user.start = at
        else:
            user.days.add((at - user.start) // 86400)

    started = [user for user in users.values() if user.start is not None]
    if not started:
        return []
    table = {week: [0, [[0, 0] for _ in data["days"]]]
             for week in range(min(u.week() for u in started), max(u.week() for u in started) + 1, 7)}
    for user in started:
        row = table[user.week()]
        row[0] += 1
        end = last_moment if user.end is None else user.end
        for number, cell in zip(data["days"], row[1]):
            if user.start + (number + 1) * 86400 <= end:
                cell[0] += 1
                if number in user.days:
                    cell[1] += 1

    result = []
    for week, (count, cells) in table.items():
        retention = []
        for number, (seen, back) in zip(data["days"], cells):
            retention.append({"day": number, "observed": seen, "retained": back,
                              "rate": None if seen == 0 else back * 10000 // seen})
        result.append({"week": date.fromordinal(week).isoformat(), "users": count, "retention": retention})
    return result
