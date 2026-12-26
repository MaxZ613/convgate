"""What must hold for every right answer, without working the answer out."""
import copy
from collections import Counter

KEYS = {"time", "samples", "missing", "mean", "rank", "flagged"}
LAST, MOST = 2_000_000_000, 1_000_000
CHANGES_PER_INPUT = 4


def check(data, output):
    samples = data["samples"]
    # Kind 1, shape: one entry per sample, exactly the keys shown, whole numbers, null only where the spec has it.
    if type(output) is not list or len(output) != len(samples):
        return "not a list with one entry per sample"
    for row in output:
        if type(row) is not dict or set(row) != KEYS:
            return "an entry has the wrong keys"
        if any(type(row[key]) is not int for key in ("time", "samples", "missing")) or type(row["flagged"]) is not bool:
            return "an entry has a value of the wrong type"
        if any(row[key] is not None and type(row[key]) is not int for key in ("mean", "rank")):
            return "mean or rank is neither null nor a whole number"
    # Kind 1, order: latest first.
    if [row["time"] for row in output] != sorted((s["time"] for s in samples), reverse=True):
        return "the times are not those of the samples, latest first"

    rows = _by_sample(data, output)
    for sample, row in zip(samples, rows):
        time, value = sample["time"], sample["value"]
        count, missing, mean, rank = row["samples"], row["missing"], row["mean"], row["rank"]
        # Kind 1, bounds: the missing samples of a window are some of its samples.
        if not 0 <= missing <= count:
            return "missing is not between 0 and samples"
        # Kind 1, bound: a window holds only samples from t - span up to t, without those at t.
        if count > sum(time - data["span"] <= other["time"] < time for other in samples):
            return "a window holds more samples than were taken during the span before it"
        # Kind 1, bound: a window holds no samples taken before a restart that is earlier than its own sample.
        for restart in data["restarts"]:
            if restart < time and count > sum(restart <= other["time"] < time for other in samples):
                return "a window holds more samples than were taken since a restart"
        # Kind 1, bound: only samples without a value and flagged ones are missing.
        if missing > sum(o["time"] < time and _gone(o, r) for o, r in zip(samples, rows)):
            return "more samples are missing than were missing or flagged before"
        if mean is None:
            # Kind 1: no rank and no flag without a usable window.
            if rank is not None or row["flagged"]:
                return "a rank or a flag without a mean"
        else:
            # Kind 1, bounds: what a usable window needs.
            if count < data["min_samples"] or missing > data["max_missing"] or missing == count:
                return "a mean for a window that is not usable"
            # Kind 1, bounds: a mean lies between the lowest and the highest of the earlier values.
            earlier = [o["value"] for o in samples if o["time"] < time and o["value"] is not None]
            if not earlier or not min(earlier) <= mean <= max(earlier):
                return "a mean outside the range of the earlier values"
        # Kind 1: a sample without a value has no rank, and only a sample with a rank is flagged.
        if value is None and rank is not None:
            return "a rank for a missing value"
        if row["flagged"] and rank is None:
            return "a flag without a rank"
        # Kind 1, bounds: places run from 1 to the number of values in the window and the sample's own.
        if rank is not None and not 1 <= rank <= count - missing + 1:
            return "a rank outside the places there are"

    groups = {}
    for sample, row in zip(samples, rows):
        groups.setdefault(sample["time"], []).append((sample["value"], row))
    for group in groups.values():
        # Kind 1: samples with the same time have the same window.
        if len({(row["samples"], row["missing"], row["mean"]) for _, row in group}) > 1:
            return "samples with the same time have different windows"
        # Kind 1, order: in the same window a higher value has no later place, and equal values have equal entries.
        ranked = sorted(((v, r["rank"], r["flagged"]) for v, r in group if r["rank"] is not None), key=lambda x: x[0])
        for (low, low_rank, low_flag), (high, high_rank, high_flag) in zip(ranked, ranked[1:]):
            if high_rank > low_rank:
                return "at one time, a higher value has a later place"
            if low == high and (low_rank, low_flag) != (high_rank, high_flag):
                return "at one time, equal values have different entries"
    return None


def changes(data, rng):
    makers = [_same, _negated, _doubled, _shifted, _usable, _levels, _longer, _emptied, _stretched]
    made = []
    for maker in rng.sample(makers, len(makers)):
        changed = maker(copy.deepcopy(data), rng) if data["samples"] else None
        if changed is not None:
            made.append((maker.__name__[1:], changed))
        if len(made) == CHANGES_PER_INPUT:
            break
    return made


def compare(name, data, output, changed, changed_output):
    old, new = _by_sample(data, output), _by_sample(changed, changed_output)
    return COMPARE[name](data, old, changed, new)


# Times scaled and moved, another order, restarts at the first and the last sample time, a sample more at the last time.

def _same(data, rng):
    samples, restarts = data["samples"], data["restarts"]
    first, last = min(s["time"] for s in samples), max(s["time"] for s in samples)
    for time in {first: 0, last: 0}:
        if time not in restarts and len(restarts) < 20:
            restarts.append(time)
    if len(samples) < 200:
        samples.append({"time": last, "value": rng.choice(samples)["value"]})
    rng.shuffle(samples)
    rng.shuffle(restarts)
    times = [s["time"] for s in samples] + restarts
    factor = rng.choice([1, 2, 3])
    if data["span"] * factor > MOST or (max(times) - min(times)) * factor > LAST:
        factor = 1
    low, high = -factor * min(times), LAST - factor * max(times)
    move = rng.randint(max(low, -1000), min(high, 1000)) if max(low, -1000) <= min(high, 1000) else low
    data["span"] *= factor
    for sample in samples:
        sample["time"] = sample["time"] * factor + move
    data["restarts"] = [time * factor + move for time in restarts]
    return data


def _compare_same(data, old, changed, new):
    # Kind 3, a scale and a shift of all times, a new order, and items added that have no effect: windows depend only on
    # the distances in time; no sample was taken before the first time or later than the last; samples at t are not in
    # the windows of t.
    factor = changed["span"] // data["span"]
    move = min(s["time"] for s in changed["samples"]) - factor * min(s["time"] for s in data["samples"])
    found = {(s["time"], s["value"]): row for s, row in zip(changed["samples"], new)}
    for sample, row in zip(data["samples"], old):
        other = found[sample["time"] * factor + move, sample["value"]]
        if any(row[key] != other[key] for key in KEYS - {"time"}):
            return "an entry changed though nothing that matters to it did"
    return None


# Every value with the opposite sign.

def _negated(data, rng):
    for sample in data["samples"]:
        if sample["value"] is not None:
            sample["value"] = -sample["value"]
    return data


def _compare_negated(data, old, changed, new):
    for a, b in zip(old, new):
        # Kind 3: halves go to zero on both sides, distances stay, so the mean only changes its sign and flags stay.
        if (a["samples"], a["missing"], a["flagged"]) != (b["samples"], b["missing"], b["flagged"]):
            return "opposite signs changed a window or a flag"
        if (a["mean"] is None) != (b["mean"] is None) or a["mean"] is not None and a["mean"] != -b["mean"]:
            return "opposite signs did not give the opposite mean"
        if (a["rank"] is None) != (b["rank"] is None):
            return "opposite signs gave or took a rank"
        # Kind 3, a bound: the order turns around, and equal values have the last of their places both times.
        if a["rank"] is not None and a["rank"] + b["rank"] < a["samples"] - a["missing"] + 2:
            return "the two ranks in opposite orders are too small together"
    return None


# Every value and the limit doubled.

def _doubled(data, rng):
    values = [s["value"] for s in data["samples"] if s["value"] is not None]
    if not values or 2 * max(map(abs, values)) > MOST or 2 * data["limit"] > MOST:
        return None
    for sample in data["samples"]:
        if sample["value"] is not None:
            sample["value"] *= 2
    data["limit"] *= 2
    return data


def _compare_doubled(data, old, changed, new):
    for a, b in _comparable(data, old, changed, new):
        # Kind 3, a scale: windows and order stay.
        if _differ(a, b, "samples", "missing", "rank") or (a["mean"] is None) != (b["mean"] is None):
            return "doubled values changed a window or a rank"
        if a["mean"] is None:
            continue
        # Kind 3, a scale: the mean doubles, up to the rounding.
        if abs(b["mean"] - 2 * a["mean"]) > 1:
            return "doubled values did not double the mean"
        # Kind 3, a scale: the mean of two values is whole or a half, and a half is rounded to zero.
        if a["samples"] - a["missing"] == 2 and abs(b["mean"]) < 2 * abs(a["mean"]):
            return "the mean of two values was rounded away from zero"
        # Kind 3, a scale: distances and the limit double.
        if b["mean"] == 2 * a["mean"] and a["flagged"] != b["flagged"]:
            return "doubled values and limit changed a flag"
    return None


# The same number added to every value.

def _shifted(data, rng):
    values = sorted(s["value"] for s in data["samples"] if s["value"] is not None)
    if not values:
        return None
    shift = rng.choice([-2 * values[len(values) // 2] + rng.choice([-1, 1]), rng.choice([-1, 1]) * rng.randint(1, 60)])
    if shift == 0 or values[0] + shift < -MOST or values[-1] + shift > MOST:
        return None
    for sample in data["samples"]:
        if sample["value"] is not None:
            sample["value"] += shift
    return data


def _compare_shifted(data, old, changed, new):
    shift = next(b["value"] - a["value"] for a, b in zip(data["samples"], changed["samples"]) if a["value"] is not None)
    for a, b in _comparable(data, old, changed, new):
        # Kind 3, a shift: windows and order stay.
        if _differ(a, b, "samples", "missing", "rank") or (a["mean"] is None) != (b["mean"] is None):
            return "shifted values changed a window or a rank"
        if a["mean"] is None:
            continue
        # Kind 3, a shift: the mean moves along. Only a half that passes zero is rounded the other way, towards where it
        # came from, and an odd number of values has no halves.
        extra = b["mean"] - a["mean"] - shift
        may_pass = (a["samples"] - a["missing"]) % 2 == 0 and a["mean"] * b["mean"] <= 0
        if extra != 0 and not (may_pass and extra == (1 if shift < 0 else -1)):
            return "the mean did not move with the values"
        # Kind 3, a shift: distances stay.
        if extra == 0 and a["flagged"] != b["flagged"]:
            return "shifted values changed a flag"
    return None


# min_samples and max_missing one higher.

def _usable(data, rng):
    if data["min_samples"] == 200 or data["max_missing"] == 200:
        return None
    data["min_samples"] += 1
    data["max_missing"] += 1
    return data


def _compare_usable(data, old, changed, new):
    for a, b in _comparable(data, old, changed, new):
        # Kind 3: neither number has a part in what a window holds.
        if _differ(a, b, "samples", "missing"):
            return "min_samples or max_missing changed a window"
        count, missing = a["samples"], a["missing"]
        if count == data["min_samples"]:
            # Kind 3: a window with exactly the old min_samples, missing ones counted, is no longer usable.
            if b["mean"] is not None:
                return "a window with too few samples is usable"
        elif a["mean"] is not None:
            # Kind 3: every other usable window stays usable, with the same mean.
            if _differ(a, b, "mean", "rank", "flagged"):
                return "a window that stays usable has another entry"
        else:
            # Kind 3: a window becomes usable if it had exactly one missing sample too many, and only then.
            gains = missing == changed["max_missing"] and missing < count and count > data["min_samples"]
            if gains != (b["mean"] is not None):
                return "one more missing sample allowed has the wrong effect"
    return None


# trim_over and limit one higher.

def _levels(data, rng):
    if data["trim_over"] == 200 or data["limit"] == MOST:
        return None
    data["trim_over"] += 1
    data["limit"] += 1
    return data


def _compare_levels(data, old, changed, new):
    value_of = {id(row): sample["value"] for sample, row in zip(data["samples"], old)}
    for a, b in _comparable(data, old, changed, new):
        # Kind 3: neither number has a part in windows, their use or ranks; ranks count the values trimming leaves out.
        if _differ(a, b, "samples", "missing", "rank") or (a["mean"] is None) != (b["mean"] is None):
            return "trim_over or limit changed a window or a rank"
        # Kind 3: only a window with exactly one value more than the old trim_over is no longer trimmed.
        if a["mean"] != b["mean"]:
            if a["samples"] - a["missing"] != changed["trim_over"]:
                return "trim_over changed the mean of a window it does not concern"
            continue
        # Kind 3: only a sample at exactly the old limit from the rounded mean loses its flag.
        if a["rank"] is not None:
            loses = abs(value_of[id(a)] - a["mean"]) == data["limit"]
            if loses != (a["flagged"] and not b["flagged"]) or b["flagged"] and not a["flagged"]:
                return "a limit one higher has the wrong effect on a flag"
    return None


# span one longer.

def _longer(data, rng):
    if data["span"] == MOST:
        return None
    data["span"] += 1
    return data


def _compare_longer(data, old, changed, new):
    at = Counter(s["time"] for s in data["samples"])
    for a, b in zip(old, new):
        # Kind 3: a window gains the samples at its new start, t - span, unless a restart keeps them out.
        begin = a["time"] - changed["span"]
        gained = b["samples"] - a["samples"]
        cut = any(begin < restart < a["time"] for restart in data["restarts"])
        if not 0 <= gained <= at[begin] or not cut and gained != at[begin]:
            return "a span one longer added the wrong samples"
    for a, b in _comparable(data, old, changed, new):
        # Kind 3: a window that has no sample at its new start stays as it is.
        if not at[a["time"] - changed["span"]] and _differ(a, b, *KEYS):
            return "a span one longer changed an entry it does not concern"
    return None


# One value, far from the others, replaced by null.

def _emptied(data, rng):
    known = [s for s in data["samples"] if s["value"] is not None]
    last = max(s["time"] for s in data["samples"])
    middle = sorted(s["value"] for s in known)[len(known) // 2] if known else 0
    known = [s for s in known if s["time"] < last]
    if not known:
        return None
    far = sorted(known, key=lambda s: -abs(s["value"] - middle))[:2]
    rng.choice(far)["value"] = None
    return data


def _compare_emptied(data, old, changed, new):
    # Kind 3: missing samples are counted too, so no window holds more or fewer samples.
    if any(a["samples"] != b["samples"] for a, b in zip(old, new)):
        return "a value replaced by null changed the number of samples in a window"
    emptied = next(i for i, (a, b) in enumerate(zip(data["samples"], changed["samples"])) if a != b)
    for a, b in _comparable(data, old, changed, new):
        # Kind 3: for later windows a flagged sample is a missing one already; its own window doesn't depend on its value.
        keys = ("missing", "mean") if a is old[emptied] else ("missing", "mean", "rank", "flagged")
        if _differ(a, b, *keys):
            return "a value replaced by null changed an entry it does not concern"
    return None


# One highest value raised, or one lowest value lowered.

def _stretched(data, rng):
    known = [s for s in data["samples"] if s["value"] is not None]
    if not known:
        return None
    side = rng.choice([1, -1])
    end = max(side * s["value"] for s in known)
    sample = rng.choice([s for s in known if side * s["value"] == end])
    sample["value"] += side * rng.randint(1, max(10, data["limit"] // 2))
    return data if abs(sample["value"]) <= MOST else None


def _compare_stretched(data, old, changed, new):
    moved = next(i for i, (a, b) in enumerate(zip(data["samples"], changed["samples"])) if a != b)
    before, after = data["samples"][moved], changed["samples"][moved]
    side = 1 if after["value"] > before["value"] else -1
    value_of = {id(row): sample["value"] for sample, row in zip(data["samples"], old)}
    for a, b in _comparable(data, old, changed, new):
        # Kind 3: the values have no part in what a window holds or needs.
        if _differ(a, b, "samples", "missing") or (a["mean"] is None) != (b["mean"] is None):
            return "one value changed a window"
        if a["mean"] is None:
            continue
        # Kind 3: one highest and one lowest value are left out of a trimmed mean, however far out they are, and a window
        # without the sample stays as it is.
        trimmed = a["samples"] - a["missing"] > data["trim_over"]
        if (trimmed or a["time"] <= before["time"]) and a["mean"] != b["mean"]:
            return "a value that is left out changed a mean"
        # Kind 3: a mean moves with a value in it, never against it.
        if side * (b["mean"] - a["mean"]) < 0:
            return "a mean moved against the value that changed"
        if a is old[moved]:
            # Kind 3: a higher value has no later place, a lower one no earlier place.
            if side * (b["rank"] - a["rank"]) > 0:
                return "a rank moved against its value"
            continue
        # Kind 3: the end of the order stays the end, so other values keep their places.
        if value_of[id(a)] != before["value"] and a["rank"] != b["rank"]:
            return "one value moved further out changed the rank of another"
        # Kind 3: the same value and the same mean give the same flag.
        if a["mean"] == b["mean"] and a["flagged"] != b["flagged"]:
            return "a flag changed without a reason"
    return None


COMPARE = {
    "same": _compare_same, "negated": _compare_negated, "doubled": _compare_doubled, "shifted": _compare_shifted,
    "usable": _compare_usable, "levels": _compare_levels, "longer": _compare_longer, "emptied": _compare_emptied,
    "stretched": _compare_stretched,
}


def _by_sample(data, output):
    """The entries in the order of `samples`: latest first, and samples with the same time as they are listed."""
    samples = data["samples"]
    order = sorted(range(len(samples)), key=lambda i: -samples[i]["time"])
    rows = [None] * len(samples)
    for i, row in zip(order, output):
        rows[i] = row
    return rows


def _gone(sample, row):
    return sample["value"] is None or row["flagged"]


def _differ(a, b, *keys):
    return any(a[key] != b[key] for key in keys)


def _comparable(data, old, changed, new):
    """Pairs of entries with no sample in reach that is missing for later windows in only one of the two answers."""
    span = max(data["span"], changed["span"])
    parted = {s["time"] for s, a, t, b in zip(data["samples"], old, changed["samples"], new) if _gone(s, a) != _gone(t, b)}
    for a, b in zip(old, new):
        time = a["time"]
        if not any(time - span <= p < time and not any(p < r < time for r in data["restarts"]) for p in parted):
            yield a, b
