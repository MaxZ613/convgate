"""Look up each event's user by bisection in the device's sign-ins, and let a Session object decide what it accepts."""

from bisect import bisect_left
from itertools import groupby
from operator import itemgetter


class Session:
    def __init__(self, user, number, time):
        self.user = user
        self.number = number
        self.first = time
        self.last_event = time
        self.last_click = time
        self.left_at = None
        self.clicks = 0
        self.source = None

    def accepts(self, event, idle, max_length):
        if self.left_at is not None:
            return False
        if event["time"] - self.last_event >= idle or event["time"] - self.first > max_length:
            return False
        return None in (event["source"], self.source) or event["source"] == self.source

    def add(self, event):
        self.last_event = event["time"]
        if event["type"] == "click":
            self.clicks += 1
            self.last_click = event["time"]
            if self.source is None:
                self.source = event["source"]
        elif event["type"] == "leave":
            self.left_at = event["time"]

    @property
    def end(self):
        return self.last_click if self.left_at is None else self.left_at

    def report(self):
        return {"user": self.user, "start": self.first, "end": self.end, "clicks": self.clicks, "source": self.source}


def solve(data):
    keyed = sorted((e["time"], i) for i, e in enumerate(data["events"]))
    sign_ins = {}
    for key in keyed:
        event = data["events"][key[1]]
        if event["user"] is not None:
            sign_ins.setdefault(event["device"], []).append(key)

    rows = []
    left_out = 0
    for key in keyed:
        event = data["events"][key[1]]
        known = sign_ins.get(event["device"], [])
        place = bisect_left(known, key)
        if place == len(known):
            left_out += 1
        else:
            rows.append((data["events"][known[place][1]]["user"], key, event))
    rows.sort(key=itemgetter(0, 1))

    sessions = []
    for user, group in groupby(rows, key=itemgetter(0)):
        session = None
        kept = None
        for _, _, event in group:
            is_click = event["type"] == "click"
            if is_click:
                if kept and kept["page"] == event["page"] and event["time"] <= kept["time"] + data["repeat"]:
                    continue
                kept = event
            if session is None or not session.accepts(event, data["idle"], data["max_length"]):
                if not is_click:
                    continue
                session = Session(user, len(sessions), event["time"])
                sessions.append(session)
            session.add(event)

    sessions.sort(key=lambda s: (s.first, s.user, s.number))
    counted = [s.end - s.first for s in sessions if s.clicks >= 2]
    n = len(counted)
    return {
        "sessions": [s.report() for s in sessions],
        "average": (2 * sum(counted) + n) // (2 * n) if n else None,
        "left_out": left_out,
    }
