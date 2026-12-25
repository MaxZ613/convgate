"""Wrong: a removed click still keeps the session from going idle."""


class Session:
    def __init__(self, number, user, start):
        self.number, self.user, self.start = number, user, start
        self.end = self.latest = start
        self.clicks, self.source, self.closed = 0, None, False


def solve(data):
    events = sorted(data["events"], key=lambda e: e["time"])
    waiting = {}
    names = {}
    for at, event in enumerate(events):
        waiting.setdefault(event["device"], []).append(at)
        if event["user"] is not None:
            for earlier in waiting.pop(event["device"]):
                names[earlier] = event["user"]

    kept, current, sessions = {}, {}, []
    for at, event in enumerate(events):
        if at not in names:
            continue
        user, time, kind = names[at], event["time"], event["type"]
        repeated = False
        if kind == "click":
            page, when = kept.get(user, (None, 0))
            repeated = page == event["page"] and time <= when + data["repeat"]
            if not repeated:
                kept[user] = (event["page"], time)

        session = current.get(user)
        if session and (session.closed or time >= session.latest + data["idle"]
                        or time > session.start + data["max_length"]):
            session = None
        if kind == "click" and not repeated:
            source = event["source"]
            if session is None or (source and session.source and source != session.source):
                session = current[user] = Session(len(sessions), user, time)
                sessions.append(session)
            session.clicks += 1
            session.source = session.source or source
            session.end = time
        elif session is None:
            continue
        elif kind == "leave":
            session.closed = True
            session.end = time
        session.latest = time

    sessions.sort(key=lambda s: (s.start, s.user, s.number))
    long = [s.end - s.start for s in sessions if s.clicks > 1]
    average = None
    if long:
        average, rest = divmod(sum(long), len(long))
        average += 2 * rest >= len(long)
    return {
        "sessions": [
            {"user": s.user, "start": s.start, "end": s.end, "clicks": s.clicks, "source": s.source} for s in sessions
        ],
        "average": average,
        "left_out": len(events) - len(names),
    }
