"""Wrong: counts an event at exactly midnight UTC in the day before."""
from datetime import datetime, timedelta


def solve(data):
    events = [(datetime.fromisoformat(event["at"]), event["value"]) for event in data["events"]]
    midnight = datetime.fromisoformat(data["first_day"] + "T00:00:00+00:00")
    final = datetime.fromisoformat(data["last_day"] + "T00:00:00+00:00")
    answer = []
    while midnight <= final:
        following = midnight + timedelta(days=1)
        total = sum(value for instant, value in events if midnight < instant <= following)
        answer.append([midnight.strftime("%Y-%m-%d"), total])
        midnight = following
    return answer
