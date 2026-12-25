"""Wrong: it counts the events of a day instead of adding up their values."""
from datetime import datetime, timedelta


def solve(data):
    instants = [datetime.fromisoformat(event["at"]) for event in data["events"]]
    midnight = datetime.fromisoformat(data["first_day"] + "T00:00:00+00:00")
    final = datetime.fromisoformat(data["last_day"] + "T00:00:00+00:00")
    answer = []
    while midnight <= final:
        following = midnight + timedelta(days=1)
        total = sum(midnight <= instant < following for instant in instants)
        answer.append([midnight.strftime("%Y-%m-%d"), total])
        midnight = following
    return answer
