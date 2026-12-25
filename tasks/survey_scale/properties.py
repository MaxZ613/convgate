"""What must hold for any right survey report. No property works out a score, a band or a statistic from the sheets of `data`."""
import copy
import json
from fractions import Fraction
from math import gcd


def valid(data, answer):
    return answer is not None and data["lowest"] <= answer <= data["highest"]


def sizes_of(data):
    sizes = {}
    for item in data["items"]:
        sizes[item["scale"]] = sizes.get(item["scale"], 0) + 1
    return sizes


def check(data, output):
    sizes, low, high = sizes_of(data), data["lowest"], data["highest"]
    people, scales = output["people"], output["scales"]
    # Kind 1, shape, names and order: scales in the order of `items`, every person once.
    if set(output) != {"people", "scales"} or [row["scale"] for row in scales] != list(sizes):
        return "scales does not have one entry per scale, in the order of items"
    if sorted(p["person"] for p in people) != sorted({sheet["person"] for sheet in data["sheets"]}):
        return "people does not have one entry per person"
    # Kind 1, order: people stand as their sheets do. Told only for two people whose sheets don't interleave.
    places = {}
    for n, sheet in enumerate(data["sheets"]):
        places.setdefault(sheet["person"], []).append(n)
    for one, two in zip(people, people[1:]):
        if min(places[one["person"]]) > max(places[two["person"]]):
            return "people are not in the order of their sheets"
    bands = {}
    for person in people:
        if set(person) != {"person", "flat", "scores"} or type(person["flat"]) is not bool:
            return "a person's entry does not have the right form"
        if len(person["scores"]) != len(scales):
            return "a person does not have one score per scale"
        for cell, size in zip(person["scores"], sizes.values()):
            if cell is None:
                continue
            if set(cell) != {"score", "band"} or type(cell["score"]) is not int or type(cell["band"]) is not int:
                return "a score does not have the right form"
            # Kind 1, bounds: every item of the scale adds between `lowest` and `highest`.
            if not size * low <= cell["score"] <= size * high or not 0 <= cell["band"] <= len(data["cuts"]):
                return "a score or a band is out of bounds"
            if bands.setdefault(cell["score"], cell["band"]) != cell["band"]:
                return "equal scores are in different bands"
    # Kind 1, order inside the output: a higher score is never in a lower band.
    in_order = [bands[score] for score in sorted(bands)]
    if in_order != sorted(in_order):
        return "a higher score is in a lower band"
    for k, row in enumerate(scales):
        if set(row) != {"scale", "n", "mean", "variance"} or type(row["n"]) is not int:
            return "a scale's entry does not have the right form"
        shown = [p["scores"][k]["score"] for p in people if p["scores"][k] and not p["flat"]]
        # Kind 2, inside the output: `n` people "have a score on it and are not left out".
        if row["n"] != len(shown):
            return "n is not the number of people with a score who are not flat"
        # Kind 1, shape: which of the two statistics there are ("`mean` is `null` if `n` is 0", "0 or 1").
        if (row["mean"] is None) != (row["n"] == 0) or (row["variance"] is None) != (row["n"] <= 1):
            return "a statistic is missing, or there though it can't be"
        for pair in (row["mean"], row["variance"]):
            # Kind 1, shape: "in lowest terms with a positive denominator".
            if pair is not None and (len(pair) != 2 or any(type(x) is not int for x in pair) or pair[1] < 1 or gcd(*pair) != 1):
                return "a fraction is not in lowest terms"
        if row["n"]:
            # Kind 2, inside the output: each score shown is at most half a point from the exact one, so the means are too.
            mean, size = Fraction(*row["mean"]), sizes[row["scale"]]
            if abs(mean - Fraction(sum(shown), len(shown))) > Fraction(1, 2):
                return "the mean is too far from the scores shown"
            if not size * low <= mean <= size * high:
                return "the mean is out of bounds"
        # Kind 1, bound
        if row["variance"] and row["variance"][0] < 0:
            return "a variance is negative"
    return None


def changes(data, rng):
    made = [new_people(data, rng)]
    if len(data["sheets"]) <= 50:
        made.append(everybody_twice(data, rng))
    others = [("no effect", no_effect(data, rng))] * 2 + [turned(data, rng)]
    if len(data["items"]) <= 20 and data["max_missing"] <= 20 and data["flat_from"] <= 20:
        others.append(doubled(data))
    made.append(rng.choice(others))
    return made


def no_effect(data, rng):
    """Codes for empty answers and the other way round, items in another order, poorer sheets added, an item nobody answered,
    and max_missing one higher where no sheet has that many missing."""
    new = copy.deepcopy(data)
    codes = [None, None, 99, data["highest"] + 1] + ([data["lowest"] - 1] if data["lowest"] else [])
    for sheet in new["sheets"]:
        sheet["answers"] = [a if valid(data, a) else rng.choice(codes) for a in sheet["answers"]]
    for sheet in rng.sample(new["sheets"], min(3, len(new["sheets"]), 100 - len(new["sheets"]))):
        # One valid answer fewer than another sheet of the person, so never the one that is used
        there = [i for i, a in enumerate(sheet["answers"]) if valid(data, a)]
        if there:
            poorer = [rng.randint(data["lowest"], data["highest"]) if valid(data, a) else a for a in sheet["answers"]]
            poorer[rng.choice(there)] = rng.choice(codes)
            new["sheets"].insert(rng.choice([len(new["sheets"]), rng.randrange(len(new["sheets"]) + 1)]),
                                 {"person": sheet["person"], "answers": poorer})
    counts = set()
    for sheet in new["sheets"]:
        gaps = dict.fromkeys(sizes_of(data), 0)
        for item, answer in zip(data["items"], sheet["answers"]):
            gaps[item["scale"]] += not valid(data, answer)
        counts |= set(gaps.values())
    if data["max_missing"] + 1 not in counts and data["max_missing"] < 40:
        new["max_missing"] += 1
    order = list(range(len(data["items"])))
    rng.shuffle(order)
    new["items"] = [new["items"][i] for i in order]
    for sheet in new["sheets"]:
        sheet["answers"] = [sheet["answers"][i] for i in order]
    if len(new["items"]) < 40:
        new["items"].append({"scale": "unanswered", "reversed": rng.random() < 0.5})
        for sheet in new["sheets"]:
            sheet["answers"].append(rng.choice(codes))
    return new


def new_people(data, rng):
    """People added whose valid answers on a scale all stand for the same item score, or for two that differ by one. The name
    of the change holds {person: [flat, [exact score as a fraction, or null, per scale]]}."""
    new, low, high = copy.deepcopy(data), data["lowest"], data["highest"]
    sizes, known = sizes_of(data), {}
    for n in range(min(rng.choice([2, 3, 4]), (100 - len(data["sheets"])) // 3)):
        name = "new" + "abcd"[n]
        same = rng.random() < 0.5  # the same number throughout, or different ones
        level = rng.randint(low, high)
        answers, exact, given = [None] * len(data["items"]), [], []
        for scale, size in sizes.items():
            there = [i for i, item in enumerate(data["items"]) if item["scale"] == scale]
            gaps = rng.choice([0, data["max_missing"], data["max_missing"], data["max_missing"] + 1])
            filled = rng.sample(there, max(0, size - gaps))
            if same:
                for i in filled:
                    answers[i] = level
                scores = {low + high - level if data["items"][i]["reversed"] else level for i in filled}
                if len(scores) > 1:  # both kinds of item: keep one kind, so that the item scores are all the same
                    kind = data["items"][filled[0]]["reversed"]
                    for i in [i for i in filled if data["items"][i]["reversed"] != kind]:
                        answers[i] = None
                        filled.remove(i)
                    scores = {low + high - level if kind else level}
                value = Fraction(*scores) if scores else None
            else:
                score = rng.randint(low, high - 1)
                value = Fraction(score)
                for k, i in enumerate(filled):
                    # With an even number of answers, half of them one point higher
                    more = len(filled) % 2 == 0 and k % 2
                    answers[i] = low + high - score - more if data["items"][i]["reversed"] else score + more
                if len(filled) % 2 == 0:
                    value += Fraction(1, 2)
            given += [answers[i] for i in filled]
            if not filled or size - len(filled) > data["max_missing"]:
                exact.append(None)
            else:
                exact.append([(value * size).numerator, (value * size).denominator])
        flat = len(given) >= data["flat_from"] and len(set(given)) == 1
        answers = [rng.choice([None, 99]) if a is None else a for a in answers]
        # "If several of them share that number, the one that comes last in `sheets` is used"
        if given:
            other = [rng.randint(low, high) if valid(data, a) else a for a in answers]
            new["sheets"].append({"person": name, "answers": other})
        new["sheets"].append({"person": name, "answers": answers})
        known[name] = [flat, exact]
    return "new people " + json.dumps(known), new


def turned(data, rng):
    new = copy.deepcopy(data)
    scale = rng.choice(list(sizes_of(data)))
    for item in new["items"]:
        if item["scale"] == scale:
            item["reversed"] = not item["reversed"]
    return f"turned {scale}", new


def other_cuts(data, rng):
    """Cuts added, up to 10, at scores that can occur. Where there are many already, some of them taken away."""
    if len(data["cuts"]) > 5:
        return sorted(rng.sample(data["cuts"], len(data["cuts"]) // 2))
    free = {cut for size in sizes_of(data).values() for cut in range(size * data["lowest"], size * data["highest"] + 1)}
    free = sorted(free - set(data["cuts"]))
    return sorted(data["cuts"] + rng.sample(free, min(len(free), 10 - len(data["cuts"]))))


def doubled(data):
    new = copy.deepcopy(data)
    new["items"] += copy.deepcopy(new["items"])
    for sheet in new["sheets"]:
        sheet["answers"] = sheet["answers"] * 2
    new["max_missing"] *= 2
    new["flat_from"] *= 2
    return "every item twice", new


def everybody_twice(data, rng):
    new = copy.deepcopy(data)
    new["cuts"] = other_cuts(data, rng)
    names = sorted({sheet["person"] for sheet in data["sheets"]})
    other = {name: "again" + "abcdefghijklmnopqrstuvwxyz"[i // 26] + "abcdefghijklmnopqrstuvwxyz"[i % 26]
             for i, name in enumerate(names)}
    new["sheets"] += [{**copy.deepcopy(sheet), "person": other[sheet["person"]]} for sheet in data["sheets"]]
    return "everybody twice", new


def compare(name, data, output, changed, changed_output):
    old, now = output["people"], changed_output["people"]
    was = {row["scale"]: row for row in output["scales"]}
    row_now = {row["scale"]: row for row in changed_output["scales"]}

    def by_scale(entry, rows):
        return {row["scale"]: cell for row, cell in zip(rows["scales"], entry["scores"])}

    # Kind 3, no effect: a code "is missing, just like an empty one", items need not stand together, only the sheet "with the
    # most valid answers is used", an item of a scale of its own touches no other scale, max_missing is "at most".
    if name == "no effect":
        for scale, row in was.items():
            if row_now[scale] != row:
                return "the statistics of a scale change though nothing that counts has changed"
        before = {p["person"]: (p["flat"], by_scale(p, output)) for p in old}
        for p in now:
            cells = by_scale(p, changed_output)
            if cells.pop("unanswered", None) is not None:
                return "there is a score without a valid answer"
            if (p["flat"], cells) != before[p["person"]]:
                return "a person's entry changes though nothing that counts has changed"
        return None

    # Kind 3, people added: they leave the others alone, and the total of the exact scores, n * mean, grows by theirs. If all
    # valid answers have the same item score, so do the replaced ones; if half are one point higher, the mean lies halfway.
    if name.startswith("new people "):
        known = json.loads(name.removeprefix("new people "))
        if now[:len(old)] != old or [p["person"] for p in now[len(old):]] != list(known):
            return "added people change the entries of others, or are not listed in the order of their sheets"
        for p in now[len(old):]:
            flat, exact = known[p["person"]]
            if p["flat"] != flat:
                return "an added person is flat, or is not, against the spec"
            for cell, value in zip(p["scores"], exact):
                if (cell is None) != (value is None):
                    return "an added person has a score with too many missing answers, or has none with few enough"
                # "rounded to a whole number, with an exact half rounded up"
                if value and cell["score"] != (2 * value[0] + value[1]) // (2 * value[1]):
                    return "an added person has the wrong score"
        for k, scale in enumerate(was):
            joined = [Fraction(*exact[k]) for flat, exact in known.values() if exact[k] and not flat]
            one, two = was[scale], row_now[scale]
            if two["n"] != one["n"] + len(joined):
                return "added people change n wrongly"
            if two["n"] and Fraction(*two["mean"]) * two["n"] != (
                    (Fraction(*one["mean"]) * one["n"] if one["n"] else 0) + sum(joined)):
                return "added people change the mean wrongly"
        return None

    # Kind 3, a mirror: with every item of one scale reversed the other way, an item score s becomes lowest + highest - s. Exact
    # scores and mean are mirrored, the variance stays, a score shown may round the other way. Flat is judged "before any
    # reversing". Other scales stay.
    if name.startswith("turned "):
        turned_scale = name.removeprefix("turned ")
        full = sizes_of(data)[turned_scale] * (data["lowest"] + data["highest"])
        for scale, row in was.items():
            new = row_now[scale]
            if scale != turned_scale and new != row:
                return "reversing the items of one scale changes another one"
            if scale == turned_scale:
                if (new["n"], new["variance"]) != (row["n"], row["variance"]):
                    return "reversing all items of a scale changes n or the variance"
                if row["n"] and Fraction(*new["mean"]) + Fraction(*row["mean"]) != full:
                    return "reversing all items of a scale does not mirror the mean"
        for p, q in zip(old, now, strict=True):
            if (p["person"], p["flat"]) != (q["person"], q["flat"]):
                return "reversing items changes who is flat, or the order"
            for scale, cell in by_scale(p, output).items():
                new = by_scale(q, changed_output)[scale]
                if scale != turned_scale and new != cell or (new is None) != (cell is None):
                    return "reversing the items of one scale changes the scores of another, or who has one"
                if scale == turned_scale and cell and new["score"] + cell["score"] - full not in (0, 1):
                    return "reversing all items of a scale does not mirror a score"
        return None

    # Kind 3, a scale: every item twice, and both limits doubled with them, doubles every exact score, so the mean doubles and
    # the variance, made of squares, becomes four times as large.
    if name == "every item twice":
        for scale, row in was.items():
            new = row_now[scale]
            if new["n"] != row["n"]:
                return "every item twice changes n"
            if row["mean"] and Fraction(*new["mean"]) != 2 * Fraction(*row["mean"]):
                return "every item twice does not double the mean"
            if row["variance"] and Fraction(*new["variance"]) != 4 * Fraction(*row["variance"]):
                return "every item twice does not make the variance four times as large"
        for p, q in zip(old, now, strict=True):
            if (p["person"], p["flat"]) != (q["person"], q["flat"]):
                return "every item twice changes who is flat, or the order"
            for cell, new in zip(p["scores"], q["scores"], strict=True):
                if (cell is None) != (new is None) or cell and abs(new["score"] - 2 * cell["score"]) > 1:
                    return "every item twice does not double a score"
        return None

    # Kind 3: everybody twice doubles n and the sum of squared differences and keeps the mean. As "divided by `n - 1`", the
    # variance times (n - 1) doubles. Some cuts come or go as well: "The band of a score is the number of cuts that lie below the
    # score shown", so a cut lifts just the scores above it by one band.
    added, gone = set(changed["cuts"]) - set(data["cuts"]), set(data["cuts"]) - set(changed["cuts"])
    for p, q in zip(old + old, now, strict=True):
        if p["flat"] != q["flat"] or [c and c["score"] for c in p["scores"]] != [c and c["score"] for c in q["scores"]]:
            return "the same sheets under other names, or other cuts, give other scores"
        for cell, new in zip(p["scores"], q["scores"]):
            if cell and new["band"] - cell["band"] != sum(c < cell["score"] for c in added) - sum(c < cell["score"] for c in gone):
                return "a cut does not lift the bands of just the scores above it"
    for scale, row in was.items():
        new = row_now[scale]
        if new["n"] != 2 * row["n"] or new["mean"] != row["mean"]:
            return "everybody twice does not double n and keep the mean"
        if row["n"] > 1 and Fraction(*new["variance"]) * (new["n"] - 1) != 2 * Fraction(*row["variance"]) * (row["n"] - 1):
            return "everybody twice does not double the squared differences"
        if row["n"] == 1 and new["variance"] != [0, 1]:
            return "two equal scores have a variance"
    return None
