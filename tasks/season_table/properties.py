"""What must hold for any right season table. No property works out a player's points or dropped results from `data`."""
import copy
import json
from datetime import date, timedelta


def check(data, output):
    # Kind 1, shape.
    if type(output) is not list or any(set(e) != {"rank", "player", "points", "starts", "dropped"} for e in output):
        return "the output does not have the right form"
    if any(type(e[key]) is not int for e in output for key in ("points", "starts")):
        return "points or starts is not a whole number"
    finished, held, names = {}, 0, set()
    for event in data["events"]:
        for result in event["results"]:
            held += 1
            names.add(result["player"])
            if result["place"] is not None:
                finished.setdefault(result["player"], set()).add(event["day"])
    # Kind 1, names: "Every player with at least one result is in the table", once.
    if sorted(e["player"] for e in output) != sorted(names):
        return "the table does not have every player once"
    # Kind 2: "Each result is a start", so all starts together are all results.
    if sum(e["starts"] for e in output) != held:
        return "the starts of all players are not as many as the results"

    ranked = [e for e in output if e["rank"] is not None]
    if output[:len(ranked)] != ranked:
        return "a player who is not ranked comes before one who is"
    # Kind 1, order: both parts of the table, and how ranks go on: 1, 2, 2, 4.
    rest = [e["player"] for e in output[len(ranked):]]
    if rest != sorted(rest):
        return "the players who are not ranked are not in alphabetical order"
    for i, entry in enumerate(ranked):
        before = ranked[i - 1] if i else None
        if type(entry["rank"]) is not int or entry["rank"] != i + 1 and not (before and entry["rank"] == before["rank"]):
            return "the ranks do not go on as they should"
        if before and entry["points"] > before["points"]:
            return "a player with more points comes later"
        if before and entry["rank"] == before["rank"]:
            if entry["points"] != before["points"] or entry["player"] < before["player"]:
                return "players share a rank with different points or not in alphabetical order"
        # Kind 1, bound: players with fewer starts are not ranked.
        if entry["starts"] < data["min_starts"]:
            return "a player with too few starts is ranked"
    for entry in output:
        dropped = entry["dropped"]
        # Kind 1, names and order: days on which the player has a place ("a disqualification is never dropped"), earliest first.
        if dropped != sorted(set(dropped)) or not set(dropped) <= finished.get(entry["player"], set()):
            return "dropped is not in order or has a day without a result that can be dropped"
        # Kind 1, bounds: at least `best` results count, or all; no result has more than the points for place 1.
        if entry["starts"] - len(dropped) < min(data["best"], entry["starts"]):
            return "more results are dropped than there are beyond `best`"
        if not 0 <= entry["points"] <= data["points"][0] * min(data["best"], entry["starts"]):
            return "the points of a player are out of bounds"

    # Kind 2: as long as nothing is dropped, the points of all players are the points of all places taken, but for rounding.
    if not any(e["dropped"] for e in output):
        pool = slack = 0
        for event in data["events"]:
            places = [r["place"] for r in event["results"] if r["place"] is not None]
            taken = sum(data["points"][:len(places)])
            pool += taken / 2 if event["day"] <= data["half_until"] else taken
            slack += len(places) - len(set(places)) + (len(places) / 2 if event["day"] <= data["half_until"] else 0)
        if abs(sum(e["points"] for e in output) - pool) > slack:
            return "the points handed out are not those of the places taken"
    return None


def changes(data, rng):
    made = [("no effect", no_effect(data, rng))]
    joined = new_players(data, rng)
    if joined:
        made.append(joined)
    new = no_effect(data, rng, shift=False)
    new["best"], new["min_starts"] = 30, 0
    made.append(("all count", new))
    return made


def next_day(text, days=1):
    return (date.fromisoformat(text) + timedelta(days=days)).isoformat()


def no_effect(data, rng, shift=True):
    """Another order, an event without results, zeros at the end of `points`, a cut-off moved between two events, and all days
    moved by as much."""
    new = copy.deepcopy(data)
    days = {event["day"] for event in new["events"]}
    for step in (1, -1):
        for _ in range(rng.randrange(6)):
            # Up: the day after must not be an event's. Down: the cut-off itself must not be one.
            ahead = next_day(new["half_until"], step)
            if not "2000-02-01" < ahead < "2099-11-01" or (ahead if step > 0 else new["half_until"]) in days:
                break
            new["half_until"] = ahead
    if len(new["events"]) < 30:
        empty = next_day(max(days, default=new["half_until"]), rng.choice([1, 9]))
        if empty < "2099-12-01":
            new["events"].append({"day": empty, "results": []})
    if len(new["points"]) < 28:
        new["points"] += [0] * rng.randrange(3)
    everything = [new["half_until"], *(event["day"] for event in new["events"])]
    by = rng.choice([1, 31, 365, -1, -40]) if shift else 0
    if not "2000-01-01" <= next_day(min(everything), by) or next_day(max(everything), by) > "2099-12-31":
        by = 0
    if by:
        new["half_until"] = next_day(new["half_until"], by)
        for event in new["events"]:
            event["day"] = next_day(event["day"], by)
    for event in new["events"]:
        rng.shuffle(event["results"])
    rng.shuffle(new["events"])
    return new


def new_players(data, rng):
    """Events added in which only new players take part. The name of the change holds what the spec says about each of them:
    {player: [points, starts, dropped days] or null}, and pairs [better, worse] for the ranking."""
    new, points, best = copy.deepcopy(data), data["points"], data["best"]
    used = {event["day"] for event in data["events"]}
    early, late = data["half_until"], max([data["half_until"], *used])
    early_days, late_days, day = [], [], early
    while len(early_days) < 14 and day > "2000-01-02":
        if day not in used:
            early_days.append(day)
        day = next_day(day, -1)
    for n in range(1, 30):
        if next_day(late, n) <= "2099-12-31":
            late_days.append(next_day(late, n))
    early_days.sort()
    room = 30 - len(data["events"])
    known, pairs, top = {}, [], points[0]

    def event(day, *places):
        new["events"].append({"day": day, "results": [{"player": p, "place": place} for p, place in places]})

    # Same points and no first place that counts. One has a dropped win, the other more points in dropped results.
    second = points[1] if len(points) > 1 else 0
    tied = (second + (points[2] if len(points) > 2 else 0)) // 2
    half_top, half_second = (top + 1) // 2, (second + 1) // 2
    pad = max(0, data["min_starts"] - best - 1)  # more early results, the same for both, to have enough starts
    need = best + 3 + pad
    if (half_top < tied and half_second < tied and half_top < 2 * half_second and need <= room
            and len(early_days) >= 3 + pad and len(late_days) >= best):
        for i in range(best):
            event(late_days[i], ("nwinner", 1), ("nwin", 2), ("nmore", 2))
        event(early_days[0], ("nwin", 1))
        event(early_days[1], ("nwinner", 1), ("nmore", 2))
        event(early_days[2], ("nwinner", 1), ("nmore", 2))
        for i in range(pad):
            event(early_days[3 + i], ("nwinner", 1), ("nwin", 2), ("nmore", 2))
        same = early_days[3:3 + pad]
        known["nwin"] = [tied * best, best + 1 + pad, [early_days[0], *same]]
        known["nmore"] = [tied * best, best + 2 + pad, [*early_days[1:3], *same]]
        known["nwinner"] = None
        pairs.append(["nmore", "nwin"])
        early_days, late_days, room = early_days[3 + pad:], late_days[best:], room - need

    # Solo winner: equal results, so the earliest are dropped, and disqualifications use up some of `best`
    out = rng.choice([0, 1, 1, 2, best, best + 1])
    wins = rng.choice([best, best + 1, best + 2])
    if out + wins <= min(room, len(late_days)) and wins + out <= 14:
        days = rng.sample(late_days[:wins + out + 3], wins + out)
        for i, day in enumerate(days):
            event(day, ("nsolo", None if i < out else 1))
        counting = max(0, best - out)
        won = sorted(days[out:])
        known["nsolo"] = [top * min(counting, wins), wins + out, won[:max(0, wins - counting)]]
        room -= wins + out
        late_days = [day for day in late_days if day not in days]

    # One early win, "rounded up"
    if room and early_days:
        event(early_days.pop(), ("nearly", 1))
        known["nearly"] = [half_top, 1, []]
        room -= 1
    # Where place 2 earns as much as place 1, first places decide, "a shared first place is a first place"
    if room >= 2 and len(late_days) >= 2 and top == second and data["min_starts"] <= 1:
        event(late_days.pop(), ("nfirst", 1), ("nshared", 1))
        event(late_days.pop(), ("nalone", 1), ("nsecond", 2))
        known.update({player: [top, 1, []] for player in ("nfirst", "nshared", "nalone", "nsecond")})
        pairs += [["nfirst", "nsecond"], ["nshared", "nsecond"], ["nalone", "nsecond"]]
        room -= 2
    # All tied for place 1 share the points of the places they take up, also beyond the end of the list
    if room and late_days:
        half = bool(early_days) and rng.random() < 0.4  # shared and rounded down first, then halved and rounded up
        together = [f"ntie{letter}" for letter in "abcdefg"[:rng.choice([2, 3, 3, 4, 7])]]
        event((early_days if half else late_days).pop(), *((name, 1) for name in together), ("nlast", None))
        share = sum(points[:len(together)]) // len(together)
        for name in together:
            known[name] = [(share + 1) // 2 if half else share, 1, []]
        known["nlast"] = [0, 1, []]
        pairs += [[a, b] for a, b in zip(together, together[1:])] if data["min_starts"] <= 1 else []
    if not known:
        return None
    for one in new["events"]:
        rng.shuffle(one["results"])
    rng.shuffle(new["events"])
    return "new players " + json.dumps([known, pairs]), new


def compare(name, data, output, changed, changed_output):
    # Kind 3, no effect: orders say nothing, an empty event has no results, places beyond the list earn 0 anyway, and the
    # cut-off counts only against the days of events ("up to and including"). Days moved by as much move `dropped`.
    if name == "no effect":
        by = 0
        if data["events"]:
            by = (min(date.fromisoformat(e["day"]) for e in changed["events"])
                  - min(date.fromisoformat(e["day"]) for e in data["events"])).days
        moved = [{**entry, "dropped": [next_day(day, by) for day in entry["dropped"]]} for entry in output]
        return None if moved == changed_output else "the table changes though nothing that counts has changed"

    old, now = {e["player"]: e for e in output}, {e["player"]: e for e in changed_output}
    # Kind 3: with room for all results none is dropped, so `points` become the points of all results. These separate players who
    # are equal in season points and first places: who shares a rank has equally many, and between two players without any
    # first place the one with more comes first.
    if name == "all count":
        if any(entry["dropped"] or entry["rank"] is None for entry in changed_output):
            return "a result is dropped or a player not ranked though everything counts"
        winners = {r["player"] for e in data["events"] for r in e["results"] if r["place"] == 1}
        ranked = [entry for entry in output if entry["rank"] is not None]
        for one, two in zip(ranked, ranked[1:]):
            all_one, all_two = now[one["player"]]["points"], now[two["player"]]["points"]
            if one["rank"] == two["rank"]:
                if all_one != all_two:
                    return "players share a rank though the points of all their results differ"
            elif one["points"] == two["points"] and not {one["player"], two["player"]} & winners and all_one <= all_two:
                return "players with equal points are not ordered by the points of all results"
        for player, entry in now.items():
            was = old[player]
            if entry["points"] < was["points"] or entry["starts"] != was["starts"]:
                return "a player has fewer points or other starts when all results count"
            if not was["dropped"] and entry["points"] != was["points"]:
                return "a player without dropped results gets other points when more may count"
        return None

    # Kind 3, players added: they meet nobody else, so the others keep their points, starts, dropped days and order. For the new
    # ones the spec states it all: a place on one's own earns its points, the later of equal results counts first, a
    # disqualification uses up one of `best`, half points are rounded up, tied players share, only first places that count
    # separate players.
    known, pairs = json.loads(name.removeprefix("new players "))
    for player, entry in old.items():
        if any(now[player][key] != entry[key] for key in ("points", "starts", "dropped")):
            return "new players in events of their own change another player's results"
    if [e["player"] for e in changed_output if e["player"] in old] != [e["player"] for e in output]:
        return "new players change the order of the others"
    for one, two in zip(output, output[1:]):
        if (one["rank"] == two["rank"]) != (now[one["player"]]["rank"] == now[two["player"]]["rank"]):
            return "new players change who shares a rank"
    for player, facts in known.items():
        if facts and [now[player][key] for key in ("points", "starts", "dropped")] != facts:
            return f"the results of {player} are not what the spec states"
    for better, worse in pairs:
        a, b = now[better]["rank"], now[worse]["rank"]
        if a is None or b is None or (a != b if better.startswith("ntie") else a >= b):
            return f"{better} and {worse} are ranked wrongly"
    return None
