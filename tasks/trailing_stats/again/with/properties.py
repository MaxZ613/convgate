"""Properties of right answers to spec.md. Each comment gives the kind (1 fact, 2 total, 3 change) and the rule."""
from collections import Counter
from itertools import groupby

KEYS = {"time", "samples", "missing", "mean", "rank", "flagged"}
WINDOW = ("samples", "missing", "mean")
LAST = 2_000_000_000
LARGEST = 1_000_000
CHANGES = 3  # how many changed inputs one input gets


# ---------------------------------------------------------------- one output

def check(data, output):
    """Why this output can't be right, or None."""
    return _shape(data, output) or _entries(data, output) or _same_time(data, output) or _growth(data, output)


def _shape(data, output):
    # Kind 1. Output: one entry per sample, exactly these keys, whole numbers, null only for mean and rank.
    if type(output) is not list or len(output) != len(data["samples"]):
        return "not a list with one entry per sample"
    for i, row in enumerate(output):
        if type(row) is not dict or set(row) != KEYS:
            return f"entry {i}: wrong keys"
        if any(type(row[key]) is not int for key in ("time", "samples", "missing")) or type(row["flagged"]) is not bool:
            return f"entry {i}: wrong type"
        if any(row[key] is not None and type(row[key]) is not int for key in ("mean", "rank")):
            return f"entry {i}: mean and rank must be whole numbers or null"
    # Kind 1. Output: ordered by time, latest first.
    if any(a["time"] < b["time"] for a, b in zip(output, output[1:])):
        return "not ordered by time, latest first"
    # Kind 2. Output: the times are those of the samples.
    if Counter(row["time"] for row in output) != Counter(sample["time"] for sample in data["samples"]):
        return "the times are not those of the samples"
    return None


def _entries(data, output):
    near, far = -1, None  # largest distance of a sample not flagged, smallest of a flagged one
    known = [sample["value"] for sample in data["samples"] if sample["value"] is not None]
    for value, row in _matched(data, output):
        where, mean, rank = f"an entry at {row['time']}", row["mean"], row["rank"]
        present = row["samples"] - row["missing"]
        # Kind 1. Output: the missing samples of a window are some of its samples.
        if not 0 <= row["missing"] <= row["samples"]:
            return f"{where}: missing is not between 0 and samples"
        # Kind 1. Usable windows: bounds that hold for a window with a mean.
        if mean is not None and (row["samples"] < data["min_samples"] or row["missing"] > data["max_missing"] or not present):
            return f"{where}: a mean for a window that is not usable"
        # Kind 1. Mean: it lies within the range of the values.
        if mean is not None and not (known and min(known) <= mean <= max(known)):
            return f"{where}: the mean is outside the range of all values"
        # Kind 1. Rank: no rank without a value or a usable window. Flagged samples: only a sample with a rank.
        if rank is not None and (value is None or mean is None):
            return f"{where}: a rank without a value or a mean"
        if rank is None:
            if row["flagged"]:
                return f"{where}: flagged without a rank"
            continue
        # Kind 1. Rank: places run from 1 to the number of values, the sample's own included.
        if not 1 <= rank <= present + 1:
            return f"{where}: the rank is not a place among the values"
        # Kind 1. Rank: in the first place alone, a value is above all others; in the last place, above none.
        if rank == 1 and mean >= value or rank == present + 1 and mean < value:
            return f"{where}: rank and mean contradict each other"
        # Kind 1. Flagged samples: a bound on the distance of a sample that is not flagged.
        distance = abs(value - mean)
        if not row["flagged"] and distance >= data["limit"]:
            return f"{where}: not flagged, but too far from the mean"
        if row["flagged"]:
            far = distance if far is None else min(far, distance)
        else:
            near = max(near, distance)
    # Kind 1. Flagged samples: one limit holds for all, and it is at least 1.
    if far is not None and far <= max(near, 0):
        return "a flagged sample is no farther from its mean than one that is not flagged"
    return None


def _same_time(data, output):
    for time, group in groupby(_matched(data, output), key=lambda pair: pair[1]["time"]):
        group = list(group)
        # Kind 1. Windows: samples with the same time have the same window.
        if any(row[key] != group[0][1][key] for _, row in group for key in WINDOW):
            return f"entries at {time} differ in samples, missing or mean"
        valued = sorted(((value, row) for value, row in group if value is not None), key=lambda pair: pair[0])
        # Kind 1. Rank: with the same window, all samples with a value have a rank or none has.
        if len({row["rank"] is None for _, row in valued}) > 1:
            return f"only some of the entries at {time} have a rank"
        if not valued or valued[0][1]["rank"] is None:
            continue
        for (low, a), (high, b) in zip(valued, valued[1:]):
            # Kind 1. Rank: places go from highest to lowest, equal values have the same one.
            if a["rank"] < b["rank"] or low == high and a["rank"] != b["rank"]:
                return f"the ranks at {time} are not in the order of the values"
        # Kind 1. Flagged samples: two values that are both closer than limit to one mean are less than 2 * limit apart.
        calm = [value for value, row in valued if not row["flagged"]]
        if calm and calm[-1] - calm[0] >= 2 * data["limit"]:
            return f"two entries at {time} are too far apart for neither to be flagged"
        # Kind 1. Flagged samples: a value between two that are close enough to the mean is close enough too.
        if calm and any(row["flagged"] and calm[0] <= value <= calm[-1] for value, row in valued):
            return f"a flagged value at {time} lies between two that are not flagged"
    return None


def _growth(data, output):
    # Kind 2. Windows, Flagged samples: from one time to the next, a window gains at most the samples of the earlier time.
    # Those without a value and the flagged ones are missing, the others are not.
    missing = present = 0
    for time, group in groupby(reversed(_matched(data, output)), key=lambda pair: pair[1]["time"]):
        group = list(group)
        row = group[0][1]
        if row["missing"] > missing:
            return f"entries at {time}: more missing samples than there can be"
        if row["samples"] - row["missing"] > present:
            return f"entries at {time}: more samples with a value than there can be"
        gone = sum(value is None or row["flagged"] for value, row in group)
        missing = row["missing"] + gone
        present = row["samples"] - row["missing"] + len(group) - gone
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    """Up to CHANGES pairs of a name and a changed input."""
    if not data["samples"]:
        return []
    made = []
    for name in rng.sample(list(MAKERS), len(MAKERS)):
        changed = MAKERS[name][0](data, rng)
        if changed is not None:
            made.append((name, changed))
            if len(made) == CHANGES:
                break
    return made


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    reason = check(data, output) or MAKERS[name][1](data, output, changed, changed_output)
    return f"{name}: {reason}" if reason else None


# Kind 3, a scale, a shift and a new order. All values times -k and limit times k, all times later by the same amount, samples
# and restarts in another order.
def _make_scaled(data, rng):
    samples, known = data["samples"], _known(data)
    factor = len(samples) + len(samples) % 2
    if max(map(abs, known), default=0) * factor > LARGEST or data["limit"] * factor > LARGEST:
        factor = 1
    room = LAST - max([sample["time"] for sample in samples] + data["restarts"])
    later = rng.randint(0, min(room, 1000))
    moved = [{"time": s["time"] + later, "value": None if s["value"] is None else -factor * s["value"]} for s in samples]
    restarts = [time + later for time in data["restarts"]]
    rng.shuffle(moved)
    rng.shuffle(restarts)
    return {**data, "samples": moved, "restarts": restarts, "limit": data["limit"] * factor}


def _compare_scaled(data, output, changed, changed_output):
    factor = changed["limit"] // data["limit"]
    old = sorted(_matched(data, output), key=lambda pair: _key(pair[1]["time"], pair[0], 1))
    new = sorted(_matched(changed, changed_output), key=lambda pair: _key(pair[1]["time"], pair[0], -1))
    pairs = _same_so_far([(value, a, b) for (value, a), (_, b) in zip(old, new)])
    for value, a, b in pairs:
        where = f"an entry at {a['time']}"
        # Windows, Usable windows: they don't depend on the size of values or the order of the input, only on time differences.
        if any(a[key] != b[key] for key in ("samples", "missing")) or (a["mean"] is None) != (b["mean"] is None):
            return f"{where}: another window"
        if a["mean"] is None:
            continue
        # Mean: rounded to the nearest whole number, from halfway towards zero, for the values and for their multiples.
        gap = abs(b["mean"]) - factor * abs(a["mean"])
        if a["mean"] * b["mean"] > 0 or (gap if factor == 1 else not -factor < 2 * gap <= factor):
            return f"{where}: the mean did not scale"
        if value is None:
            continue
        # Rank: turned around, a value and those equal to it are counted from both ends.
        if a["rank"] + b["rank"] < a["samples"] - a["missing"] + 2:
            return f"{where}: the ranks from both ends don't add up"
        # Flagged samples: distance and limit scale alike, except for the rounding of the mean.
        if a["flagged"] != b["flagged"] and not (a["flagged"] and abs(value - a["mean"]) == data["limit"]):
            return f"{where}: flagged in only one"
    # Rank: the values up to v and those from v + 1 on are all values of the window.
    for time, group in groupby(pairs, key=lambda triple: triple[1]["time"]):
        ranked = [(value, a, b) for value, a, b in group if a["rank"] is not None]
        for (low, a, turned), (high, b, _) in zip(ranked, ranked[1:]):
            if high == low + 1 and turned["rank"] + b["rank"] != a["samples"] - a["missing"] + 2:
                return f"entries at {time}: the ranks from both ends don't add up"
    return None


# Kind 3, samples added whose effect on `samples` at one time t is stated under Windows: those at t - span are in the window,
# those before it and those at t are not. If a restart cuts the window: those at the restart are in it, those before are not.
def _make_edge(data, rng):
    if len(data["samples"]) > 196:
        return None
    starts, cuts = [], []
    for time in sorted({sample["time"] for sample in data["samples"]}):
        inside = [restart for restart in data["restarts"] if time - data["span"] <= restart < time]
        if inside:
            cuts.append((max(inside), time))
        elif time >= data["span"]:
            starts.append((time - data["span"], time))
    choices = [group for group in (starts, cuts) if group]
    if not choices:
        return None
    edge, time = rng.choice(rng.choice(choices))
    added = [edge, edge, time] + ([edge - 1] if edge else [])
    return {**data, "samples": data["samples"] + [{"time": at, "value": None} for at in added]}


def _compare_edge(data, output, changed, changed_output):
    count = len(data["samples"])
    added = [sample["time"] for sample in changed["samples"][count:]]
    time, before = added[2], min(added)
    for a, b in zip(_by_sample(data, output), _by_sample(changed, changed_output)):
        if a["time"] == time and b["samples"] != a["samples"] + 2:
            return f"entries at {time}: the two samples added at the start of the window must count, and no other"
        # Windows: they hold earlier samples only.
        if a["time"] <= before and a != b:
            return f"an entry at {a['time']} changed through later samples"
    return None


# Kind 3, one missing sample added before all others, with min_samples and max_missing one higher (and all times later by the same
# amount if there is no room). Usable windows: missing samples are counted too, so windows that hold it stay as usable as they were.
def _make_filler(data, rng):
    if len(data["samples"]) == 200 or data["min_samples"] == 200 or data["max_missing"] == 200:
        return None
    times = [sample["time"] for sample in data["samples"]]
    held = max(time for time in times if time < min(times) + data["span"])
    later = max(0, data["span"] - held)
    if max(times + data["restarts"]) + later > LAST:
        return None
    samples = [{**sample, "time": sample["time"] + later} for sample in data["samples"]]
    return {**data, "samples": samples + [{"time": held + later - data["span"], "value": None}],
            "restarts": [time + later for time in data["restarts"]],
            "min_samples": data["min_samples"] + 1, "max_missing": data["max_missing"] + 1}


def _compare_filler(data, output, changed, changed_output):
    filler = changed["samples"][-1]["time"]
    for a, b in zip(_by_sample(data, output), _by_sample(changed, changed_output)):
        time = b["time"]
        if time > filler + data["span"] or any(filler < restart < time for restart in changed["restarts"]):
            continue
        if b != {**a, "time": time, "samples": a["samples"] + 1, "missing": a["missing"] + 1}:
            return f"an entry at {a['time']}: more changed than one more missing sample"
    return None


# Kind 3, one value taken away. Flagged samples: for later windows a flagged sample is a missing one already.
def _make_blank(data, rng):
    known = _known(data)
    if not known:
        return None
    middle = sorted(known)[len(known) // 2]
    last = max(sample["time"] for sample in data["samples"])
    places = [i for i, sample in enumerate(data["samples"]) if sample["value"] is not None]
    places.sort(key=lambda i: (data["samples"][i]["time"] == last, -abs(data["samples"][i]["value"] - middle)))
    place = rng.choice(places[:3])
    samples = list(data["samples"])
    samples[place] = {**samples[place], "value": None}
    return {**data, "samples": samples}


def _compare_blank(data, output, changed, changed_output):
    old, new = _by_sample(data, output), _by_sample(changed, changed_output)
    place = next(i for i, (a, b) in enumerate(zip(data["samples"], changed["samples"])) if a != b)
    time, flagged = old[place]["time"], old[place]["flagged"]
    following = min((row["time"] for row in old if row["time"] > time), default=None)
    for i, (a, b) in enumerate(zip(old, new)):
        # Windows: the number of samples doesn't depend on values, and a sample's own value is not in its window.
        if a["samples"] != b["samples"] or i == place and any(a[key] != b[key] for key in WINDOW):
            return f"an entry at {a['time']}: another window"
        if i != place and (a["time"] <= time or flagged) and a != b:
            return f"an entry at {a['time']} changed, though the value at {time} is in no window"
        # Usable windows: one more sample is missing at most.
        if a["time"] == following and not 0 <= b["missing"] - a["missing"] <= 1:
            return f"an entry at {a['time']}: missing changed by more than the one sample"
    return None


# Kind 3, a highest value raised and a lowest one lowered. Mean: a trimmed mean leaves out one highest and one lowest value.
def _make_stretched(data, rng):
    known = _known(data)
    if len(known) < 2 or min(known) == max(known) or min(known) == -LARGEST or max(known) == LARGEST:
        return None
    samples = list(data["samples"])
    for value, sign in ((max(known), 1), (min(known), -1)):
        place = rng.choice([i for i, sample in enumerate(data["samples"]) if sample["value"] == value])
        moved = value + sign * rng.randint(1, max(2, data["limit"]))
        samples[place] = {**samples[place], "value": max(-LARGEST, min(LARGEST, moved))}
    return {**data, "samples": samples}


def _compare_stretched(data, output, changed, changed_output):
    lowest = min(_known(data))
    triples = [(old["value"] if old == new else None, a, b) for old, new, a, b in zip(
        data["samples"], changed["samples"], _by_sample(data, output), _by_sample(changed, changed_output))]
    for value, a, b in _same_so_far(triples):
        where = f"an entry at {a['time']}"
        if any(a[key] != b[key] for key in ("samples", "missing")) or (a["mean"] is None) != (b["mean"] is None):
            return f"{where}: another window"
        trimmed = a["samples"] - a["missing"] > data["trim_over"]
        if trimmed and a["mean"] != b["mean"]:
            return f"{where}: a trimmed mean changed with the highest or lowest value"
        if value is None or a["rank"] is None:
            continue
        # Flagged samples: same value, same mean, same limit.
        if trimmed and a["flagged"] != b["flagged"]:
            return f"{where}: flagged in only one"
        # Rank: no value moved past another one, only away from those equal to it.
        if a["rank"] < b["rank"] or value > lowest and a["rank"] != b["rank"]:
            return f"{where}: the rank changed"
    return None


# Kind 3, another trim_over. Mean: it matters only for windows with more values than one trim_over and not more than the other.
def _make_trim(data, rng):
    choices = [size for size in (200, 200, 200, 2, 4, data["trim_over"] + 1) if size != data["trim_over"] and size <= 200]
    return {**data, "trim_over": rng.choice(choices)}


def _compare_trim(data, output, changed, changed_output):
    low, high = sorted((data["trim_over"], changed["trim_over"]))
    for _, a, b in _same_so_far(_aligned(data, output, changed, changed_output)):
        # Rank: it includes the values that trimming leaves out.
        if any(a[key] != b[key] for key in ("samples", "missing", "rank")) or (a["mean"] is None) != (b["mean"] is None):
            return f"an entry at {a['time']}: more than the mean depends on trim_over"
        if not low < a["samples"] - a["missing"] <= high and a != b:
            return f"an entry at {a['time']} changed, though trim_over makes no difference to it"
    return None


# Kind 3, min_samples set to 1 and max_missing to 0 or 200. Usable windows: then one sample is enough, and none may be missing or
# any number of them.
def _make_needs(data, rng):
    choices = [most for most in (0, 200) if (data["min_samples"], data["max_missing"]) != (1, most)]
    return {**data, "min_samples": 1, "max_missing": rng.choice(choices)}


def _compare_needs(data, output, changed, changed_output):
    for _, a, b in _same_so_far(_aligned(data, output, changed, changed_output)):
        where = f"an entry at {a['time']}"
        if any(a[key] != b[key] for key in ("samples", "missing")):
            return f"{where}: another window"
        # Mean, Rank: min_samples and max_missing decide only whether there is one.
        if a["mean"] is not None and b["mean"] is not None and a != b:
            return f"{where}: a usable window gave something else"
        if b["mean"] is None and b["samples"] > b["missing"] and (b["missing"] == 0 or changed["max_missing"] == 200):
            return f"{where}: no mean, though the window now needs only one sample"
    return None


# Kind 3, samples added at the latest time: one above all values, one below all, one missing. Windows: they are in no window.
# Rank: the highest value has the first place and the lowest one the last.
def _make_probes(data, rng):
    known = _known(data)
    if len(data["samples"]) > 197 or not known or max(known) == LARGEST or min(known) == -LARGEST:
        return None
    time = max(sample["time"] for sample in data["samples"])
    high = min(LARGEST, max(known) + rng.randint(1, data["limit"]))
    low = max(-LARGEST, min(known) - rng.randint(1, data["limit"]))
    return {**data, "samples": data["samples"] + [{"time": time, "value": value} for value in (high, low, None)]}


def _compare_probes(data, output, changed, changed_output):
    old, new = _by_sample(data, output), _by_sample(changed, changed_output)
    if any(a != b for a, b in zip(old, new)):
        return "samples added at the latest time changed other entries"
    high, low = new[len(old)], new[len(old) + 1]
    if high["rank"] is not None and (high["rank"] != 1 or low["rank"] != low["samples"] - low["missing"] + 1):
        return "the added highest and lowest values are not in the first and last place"
    return None


# Kind 3, a restart added at the time of a sample. Windows: samples taken at or before a restart keep their windows, and later ones
# can only lose samples.
def _make_restart(data, rng):
    times = sorted({sample["time"] for sample in data["samples"]})
    free = [time for time in times[1:] if time not in data["restarts"]]
    if not free or len(data["restarts"]) == 20:
        return None
    return {**data, "restarts": data["restarts"] + [rng.choice(free)]}


def _compare_restart(data, output, changed, changed_output):
    restart = changed["restarts"][-1]
    for a, b in zip(_by_sample(data, output), _by_sample(changed, changed_output)):
        if a["time"] <= restart and a != b:
            return f"an entry at {a['time']} changed through a restart at {restart}"
        if b["samples"] > a["samples"]:
            return f"an entry at {a['time']}: a restart added samples to its window"
    return None


# Kind 3, all samples before a restart taken away. Windows: no later window holds any of them.
def _make_cut(data, rng):
    times = [sample["time"] for sample in data["samples"]]
    choices = [restart for restart in data["restarts"] if min(times) < restart < max(times)]
    if not choices:
        return None
    restart = rng.choice(choices)
    # The restart comes first in the changed input, so that compare can find it.
    others = [time for time in data["restarts"] if time != restart]
    return {**data, "samples": [s for s in data["samples"] if s["time"] >= restart], "restarts": [restart] + others}


def _compare_cut(data, output, changed, changed_output):
    restart = changed["restarts"][0]
    old = [row for row in _by_sample(data, output) if row["time"] >= restart]
    pairs = list(zip(old, _by_sample(changed, changed_output)))
    # Flagged samples: those at the restart itself may have lost their flag with their window, and later windows hold them.
    if any(a["flagged"] != b["flagged"] for a, b in pairs if a["time"] == restart):
        return None
    for a, b in pairs:
        if a["time"] > restart and a != b:
            return f"an entry at {a['time']} depends on samples from before the restart at {restart}"
    return None


MAKERS = {
    "scaled": (_make_scaled, _compare_scaled),
    "edge": (_make_edge, _compare_edge),
    "filler": (_make_filler, _compare_filler),
    "blank": (_make_blank, _compare_blank),
    "stretched": (_make_stretched, _compare_stretched),
    "trim": (_make_trim, _compare_trim),
    "needs": (_make_needs, _compare_needs),
    "probes": (_make_probes, _compare_probes),
    "restart": (_make_restart, _compare_restart),
    "cut": (_make_cut, _compare_cut),
}


# ---------------------------------------------------------------- helpers

def _known(data):
    return [sample["value"] for sample in data["samples"] if sample["value"] is not None]


def _key(time, value, sign):
    return time, value is None, 0 if value is None else sign * value


def _order(data):
    """The places of the samples in the order of the output."""
    return sorted(range(len(data["samples"])), key=lambda i: -data["samples"][i]["time"])


def _matched(data, output):
    """(value of the sample, its entry), in the order of the output."""
    return [(data["samples"][i]["value"], row) for i, row in zip(_order(data), output)]


def _by_sample(data, output):
    """The entries in the order of the samples."""
    rows = [None] * len(output)
    for i, row in zip(_order(data), output):
        rows[i] = row
    return rows


def _aligned(data, output, changed, changed_output):
    values = [sample["value"] for sample in data["samples"]]
    return list(zip(values, _by_sample(data, output), _by_sample(changed, changed_output)))


def _same_so_far(triples):
    """Those up to the first time at which the two outputs flag different samples. Later windows may differ for that reason."""
    first = min((a["time"] for _, a, b in triples if a["flagged"] != b["flagged"]), default=LAST)
    return [triple for triple in triples if triple[1]["time"] <= first]
