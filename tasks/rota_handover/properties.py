"""What must hold for any right answer. The number before each property is its kind in the brief."""
from datetime import date, datetime, timedelta

DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)
HOUR = timedelta(hours=1)
UNKNOWN = "?"  # not a name: only letters are allowed in one


def _time(text):
    return datetime.fromisoformat(text)


def _text(moment):
    return moment.isoformat(timespec="minutes")


def _midnight(day):
    return datetime.fromisoformat(day + "T00:00")


def _period(value):
    return _time(value["start"]), _time(value["end"])


def _covers(data):
    return [(*_period(cover), cover["person"]) for cover in data["covers"]]


def _stretches(output):
    return [(*_period(stretch), stretch["person"]) for stretch in output["stretches"]]


def _first(data):
    return _time(f"{data['first_day']}T{data['handover']}")


def _turn(data, turn):
    """Start and end of a turn. Turns are numbered from 0 in this file."""
    length = data["turn_days"] * DAY
    return _first(data) + turn * length, _first(data) + (turn + 1) * length


def _up(minutes):
    return -(-minutes // 60)


def check(data, output):
    # 1, "Output": shape and types.
    if type(output) is not dict or set(output) != {"stretches", "points"}:
        return "not an object with the right keys"
    if not output["stretches"] or any(set(s) != {"start", "end", "person"} for s in output["stretches"]):
        return "a stretch does not have the right keys"
    if any(set(p) != {"person", "points"} or type(p["points"]) is not int for p in output["points"]):
        return "an entry of points does not have the right keys"
    if any(_text(_time(s[key])) != s[key] for s in output["stretches"] for key in ("start", "end")):
        return "a time is not written YYYY-MM-DDTHH:MM"
    people, stretches = data["people"], _stretches(output)
    # 1, "covers the whole reported time, earliest first", "without interruption", "runs on if the person stays the same".
    if output["stretches"][0]["start"] != data["report"]["start"] or output["stretches"][-1]["end"] != data["report"]["end"]:
        return "the stretches don't cover the reported time"
    if any(a >= b or not (who is None or who in people) for a, b, who in stretches):
        return "a stretch is empty, or its person is not on the team"
    if any(one[1] != two[0] or one[2] == two[2] for one, two in zip(stretches, stretches[1:])):
        return "two stretches leave a gap, overlap or belong together"
    # 1, "one entry for everyone in people", "the most points first, equal ones in the order of people".
    points = {p["person"]: p["points"] for p in output["points"]}
    if len(output["points"]) != len(people) or points.keys() != set(people):
        return "not one entry of points per person"
    order = [(-p["points"], people.index(p["person"])) for p in output["points"]]
    if order != sorted(order):
        return "the points are not in order"
    # 1, "one point for each hour", some counted twice, "rounded up for each stretch": bounds with every hour counted once
    # and every hour counted twice.
    for person in people:
        own = [(b - a) // MINUTE for a, b, who in stretches if who == person]
        if not sum(map(_up, own)) <= points[person] <= sum(_up(2 * minutes) for minutes in own):
            return "fewer points than hours, or more than twice as many"
    # 1, "a person is free for a turn if no part of it falls on one of their days off", and a swap never gives them another:
    # nobody is on call on their day off, except in a cover of their own.
    covers = _covers(data)
    for off in data["days_off"]:
        day = _midnight(off["date"])
        for a, b, who in stretches:
            if who == off["person"] and a < day + DAY and day < b:
                left = max(a, day)
                for c, d, _ in sorted(cover for cover in covers if cover[2] == who):
                    if c <= left:
                        left = max(left, d)
                if left < min(b, day + DAY):
                    return "somebody has a turn on their day off"
    # 1, "the turn before it was not planned for them": without swaps, nobody goes on into their next turn.
    if not data["swaps"]:
        for turn in range(1, data["turns"]):
            change = _turn(data, turn)[0]
            if any(a < change < b and who for a, b, who in stretches) and not any(a <= change <= b for a, b, _ in covers):
                return "somebody has two turns in a row"
    return None


def _touched(data, first_date, last_date):
    """The first and last turn that some part of these days falls on."""
    length = data["turn_days"] * DAY
    one = (_midnight(first_date) - _first(data)) // length
    two = (_midnight(last_date) + DAY - MINUTE - _first(data)) // length
    return max(0, one), min(data["turns"] - 1, two)


def changes(data, rng):
    found = [("written differently", _rewritten(data, rng)), _swap_and_cover(data, rng), _report_cut(data, rng)]
    if changed := _more_days_off(data, rng):
        found.append(changed)
    return [item for item in found if item]


def _new_names(data):
    """Names whose alphabetical order is the reverse of the order in `people`."""
    return {person: chr(ord("z") - i) + "x" for i, person in enumerate(data["people"])}


def _rewritten(data, rng):
    first, last = _first(data), _turn(data, data["turns"] - 1)[1]
    times = [first, last, *(time for cover in _covers(data) for time in cover[:2])]
    days_off = data["days_off"]
    dates = [date.fromisoformat(off["date"]) for off in days_off]
    low = min(min(times).date(), *dates, first.date()) - date(2000, 1, 8)
    high = date(2099, 12, 24) - max(max(times).date(), *dates, last.date())
    by = rng.randint(-(low.days // 7), high.days // 7) if low.days >= 7 and high.days >= 7 else 0
    by = max(-(low.days // 7), min(by, high.days // 7)) if low.days >= 7 and high.days >= 7 else 0
    shift = 7 * by * DAY
    names = _new_names(data)
    moved = [{"person": names[off["person"]], "date": (_midnight(off["date"]) + shift).date().isoformat()}
             for off in days_off]
    if len(moved) <= 190:  # the day before the rota, and the day on which its last minute was the day before
        idle = [first.date() - DAY, (last - MINUTE).date() + DAY]
        there = {(off["person"], off["date"]) for off in moved}
        for day in idle:
            day += shift
            person = names[rng.choice(data["people"])]
            if 2000 <= day.year <= 2099 and (person, day.isoformat()) not in there:
                moved.append({"person": person, "date": day.isoformat()})
    rng.shuffle(moved)
    covers = []
    for cover in data["covers"]:
        a, b = _period(cover)
        entry = {"person": names[cover["person"]], "start": _text(a + shift), "end": _text(b + shift)}
        if len(covers) + 2 * len(data["covers"]) < 20:
            covers.append({**entry, "person": names[rng.choice(data["people"])]})
        covers.append(entry)
    swaps = [swap[::-1] for swap in data["swaps"]]
    if data["turns"] > 1 and len(swaps) <= 18:
        swap = rng.sample(range(1, data["turns"] + 1), 2)
        swaps += [swap, swap[:]]
    a, b = _period(data["report"])
    return {**data, "people": [names[person] for person in data["people"]], "days_off": moved, "swaps": swaps,
            "covers": covers, "first_day": (first + shift).date().isoformat(),
            "report": {"start": _text(a + shift), "end": _text(b + shift)}}


def _swap_and_cover(data, rng):
    a, b = _period(data["report"])
    minutes = (b - a) // MINUTE
    at = a + rng.randrange(minutes) * MINUTE
    if data["covers"] and rng.random() < 0.5:  # around the start of another cover
        at = min(max(_time(rng.choice(data["covers"])["start"]) - 10 * MINUTE, a), b - MINUTE)
    long = rng.choice([1, 15, 20, 29, 30, 30, 30, 600, 3000])
    cover = {"person": rng.choice(data["people"]), "start": _text(at), "end": _text(at + long * MINUTE)}
    swaps, turns, n = data["swaps"], data["turns"], len(data["people"])
    if turns > 1 and len(swaps) < 20:
        one = rng.randint(1, turns)
        others = [one + step for step in (n - 1, 1 - n, n - 1, 1 - n, n - 1, 1 - n, 1, -1) if 1 <= one + step <= turns]
        swaps = swaps + [[one, rng.choice(others)]]
    covers = data["covers"] + [cover] if len(data["covers"]) < 20 and (at + long * MINUTE).year < 2100 else data["covers"]
    return "swap and cover added", {**data, "swaps": swaps, "covers": covers}


def _report_cut(data, rng):
    a, b = _period(data["report"])
    minutes = (b - a) // MINUTE
    cut = 60 * rng.choice([1, 2, 3, 5, 8]) if rng.random() < 0.7 else rng.randint(1, minutes)
    if cut >= minutes:
        return None
    report = {"start": _text(a), "end": _text(b - cut * MINUTE)}
    if rng.random() < 0.5:
        report = {"start": _text(a + cut * MINUTE), "end": _text(b)}
    return "report cut", {**data, "report": report}


def _more_days_off(data, rng):
    """From some day on, on which nobody has a day off or a swap: first one person is off for so long that everybody else
    has a turn, then the whole team is off for a day or two."""
    turns, n, days = data["turns"], len(data["people"]), data["turn_days"]
    calm = max([0, *(max(swap) for swap in data["swaps"]),
                *(_touched(data, off["date"], off["date"])[1] + 1 for off in data["days_off"])])
    first = date.fromisoformat(data["first_day"])
    start = first + (calm * days + 1) * DAY  # touches no turn before `calm`
    for _ in range(8):
        one = start + rng.randint(0, 2) * DAY
        both = one + ((n - 1) * days + rng.randint(0, 1) if n > 2 else 0) * DAY
        last = both + rng.randint(0, 1) * DAY
        if last.year > 2099:
            return None
        begin, _ = _touched(data, one.isoformat(), one.isoformat())
        empty, end = _touched(data, both.isoformat(), last.isoformat())
        if end + 1 >= turns or begin < calm or n > 2 and empty - begin < n - 1:
            continue
        person = rng.choice(data["people"])
        added = [{"person": person, "date": (one + i * DAY).isoformat()} for i in range((both - one).days)]
        added += [{"person": who, "date": (both + i * DAY).isoformat()}
                  for i in range((last - both).days + 1) for who in data["people"]]
        if len(data["days_off"]) + len(added) <= 200:
            return f"days off added {begin} {empty} {end} {person}", {**data, "days_off": data["days_off"] + added}
    return None


def _at(stretches, moment):
    return next(who for a, b, who in stretches if a <= moment < b)


def _pieces(data, *times):
    """The reported time, cut wherever one of the periods in `times` begins or ends."""
    start, end = _period(data["report"])
    cuts = sorted({start, end} | {time for period in times for time in period[:2] if start < time < end})
    return list(zip(cuts, cuts[1:]))


def _holders(data, stretches):
    """Who has each turn according to the output, read off at a reported moment without a cover, or UNKNOWN."""
    covers = _covers(data)
    found = [UNKNOWN] * data["turns"]
    length = data["turn_days"] * DAY
    for a, b in _pieces(data, *covers, *(_turn(data, turn) for turn in range(data["turns"]))):
        if not any(c <= a < d for c, d, _ in covers):
            found[(a - _first(data)) // length] = _at(stretches, a)
    return found


def _points(output):
    return {p["person"]: p["points"] for p in output["points"]}


def _same_stretches_same_points(output, changed_output):
    """Points are "the sum over their stretches": whoever keeps all their stretches keeps their points."""
    old, new, one, two = _points(output), _points(changed_output), _stretches(output), _stretches(changed_output)
    for person in old:
        if [s for s in one if s[2] == person] == [s for s in two if s[2] == person] and old[person] != new[person]:
            return "somebody with the same stretches has other points"
    return None


def compare(name, data, output, changed, changed_output):
    if name == "written differently":
        return _compare_rewritten(data, output, changed, changed_output)
    if reason := _same_stretches_same_points(output, changed_output):
        return reason
    if name == "report cut":
        return _compare_cut(output, changed, changed_output)
    if name == "swap and cover added":
        return _compare_swap_and_cover(data, output, changed, changed_output)
    return _compare_days_off(name, data, output, changed, changed_output)


def _compare_rewritten(data, output, changed, changed_output):
    # 3. None of this has an effect: other names, all dates moved by whole weeks, another order of days_off and inside a
    # swap, a day off on a day the rota does not touch, the same swap made twice at the end ("a swap exchanges the people who
    # have the two turns at that moment"), and a cover in front of one for the very same time ("the one that comes later
    # holds").
    names = _new_names(data)
    shift = _first(changed) - _first(data)
    old = [(a + shift, b + shift, names.get(who)) for a, b, who in _stretches(output)]
    if old != _stretches(changed_output):
        return "the same rota, written differently, has other stretches"
    if [(names[p["person"]], p["points"]) for p in output["points"]] != \
            [(p["person"], p["points"]) for p in changed_output["points"]]:
        return "the same rota, written differently, gives other points"
    return None


def _compare_cut(output, changed, changed_output):
    # 3, "whatever lies outside report is cut off and plays no part in what follows".
    start, end = _period(changed["report"])
    old, new = _stretches(output), _stretches(changed_output)
    if [(max(a, start), min(b, end), who) for a, b, who in old if a < end and start < b] != new:
        return "a shorter report does more than cut off stretches"
    # 3, "one point for each hour", "a Saturday or a Sunday counted twice": taking whole hours off a stretch takes that many
    # points, twice as many on a weekend. Only if the part cut off is in one stretch and all or none of it on a weekend.
    a, b, who = old[0] if start > old[0][0] else old[-1]
    gone = (a, start) if start > old[0][0] else (end, b)
    if gone[0] < a or gone[1] >= b and gone[0] <= a or who is None or (gone[1] - gone[0]) % HOUR:
        return None
    hours = (gone[1] - gone[0]) // HOUR
    lost = _points(output)[who] - _points(changed_output)[who]
    free = {(gone[0] + i * HOUR).weekday() >= 5 for i in range(hours)} | {(gone[1] - MINUTE).weekday() >= 5}
    if not hours <= lost <= 2 * hours or len(free) == 1 and lost != hours * (1 + free.pop()):
        return "cutting off some hours takes a wrong number of points"
    return None


def _compare_swap_and_cover(data, output, changed, changed_output):
    # 3, "a swap exchanges the people who have the two turns at that moment", "is void if it would give somebody a turn for
    # which they are not free", "may give somebody two turns in a row", and "during a cover its person is on call instead",
    # "the one that comes later in covers holds": a swap and a cover added at the end of their lists have only this effect.
    old, new = _stretches(output), _stretches(changed_output)
    covers, holders = _covers(data), _holders(data, old)
    added = _covers(changed)[len(covers):]
    given = {}  # {turn: who has it after the swap}
    if len(changed["swaps"]) > len(data["swaps"]):
        one, two = (turn - 1 for turn in changed["swaps"][-1])
        given = {one: holders[two], two: holders[one]}
        if UNKNOWN in given.values():
            given = {one: UNKNOWN, two: UNKNOWN}
        elif any(_is_off(data, who, turn) for turn, who in given.items()):
            given = {}
    for a, b in _pieces(data, *old, *new, *covers, *added, *(_turn(data, turn) for turn in range(data["turns"]))):
        want = _at(old, a)
        turn = (a - _first(data)) // (data["turn_days"] * DAY)
        if turn in given and not any(c <= a < d for c, d, _ in covers):
            want = given[turn]
        for c, d, who in added:
            if c <= a < d:
                want = who
        if want != UNKNOWN and _at(new, a) != want:
            return "a swap and a cover at the end of their lists have another effect than they should"
    # 3, "the points of each stretch are rounded up": one more stretch of half an hour or less is one more point.
    for c, d, who in added:
        before, after = ({s for s in stretches if s[2] == who} for stretches in (old, new))
        if before < after and len(after - before) == 1:
            (a, b, _), = after - before
            if b - a <= HOUR / 2 and _points(changed_output)[who] != _points(output)[who] + 1:
                return "a short stretch more is not one point more"
    return None


def _is_off(data, person, turn):
    a, b = _turn(data, turn)
    return any(off["person"] == person and a < _midnight(off["date"]) + DAY and _midnight(off["date"]) < b
               for off in data["days_off"])


def _compare_days_off(name, data, output, changed, changed_output):
    # 3, "everybody else keeps their place, including those who were passed over" and "if nobody can take a turn, it is
    # vacant and the queue stays as it is". From turn `begin` on nobody was off. Now `person` is off from there to `end`, and
    # everybody from `empty` to `end`. Nothing changes before. The others go on in the same order without `person`, the turns
    # with everybody off are vacant, and after them it is `person`, by then at the front, who has the next turn.
    begin, empty, end = map(int, name.split()[3:6])
    person = name.split()[6]
    old, new = _holders(data, _stretches(output)), _holders(data, _stretches(changed_output))

    def differ(ones, others):
        return any(one != other and UNKNOWN not in (one, other) for one, other in zip(ones, others))

    if differ(old[:begin], new[:begin]):
        return "a later day off changed an earlier turn"
    if any(who not in (None, UNKNOWN) for who in new[empty:end + 1]):
        return "somebody has a turn with everybody off"
    if empty == begin:  # nobody is passed over: all turns are put off
        return "a vacant turn changed the queue" if differ(old[begin:], new[end + 1:]) else None
    if person in new[begin:empty] or new[end + 1] not in (person, UNKNOWN):
        return "somebody passed over because of days off did not keep their place"
    others = [[who for who in turns if who not in (person, None)] for turns in (old[begin:], new[begin:])]
    if UNKNOWN not in others[0] + others[1] and differ(*others):
        return "a day off of one person changed the order of the others"
    return None
