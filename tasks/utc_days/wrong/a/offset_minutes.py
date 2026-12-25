"""Wrong: it uses only the hours of the offset."""
from datetime import datetime, timedelta


def to_utc(at):
    local, zone = datetime.fromisoformat(at[:19]), at[19:]
    if zone == "Z":
        return local
    return local - timedelta(hours=int(zone[:3]))


def solve(data):
    events = [(to_utc(event["at"]), event["value"]) for event in data["events"]]
    midnight = datetime.fromisoformat(data["first_day"])
    final = datetime.fromisoformat(data["last_day"])
    answer = []
    while midnight <= final:
        following = midnight + timedelta(days=1)
        total = sum(value for instant, value in events if midnight <= instant < following)
        answer.append([midnight.strftime("%Y-%m-%d"), total])
        midnight = following
    return answer
