"""Properties of right answers, for the hardened grader. Each one names its kind (1, 2 or 3) and the rule of the spec."""
from collections import Counter

LAST = 2_000_000_000
MOST = 1_000_000
KEYS = {"time", "samples", "missing", "mean", "rank", "flagged"}


# ---- one output ----

def check(data, output):
    samples = data["samples"]
    # Kind 1, shape. "A list with one entry per sample", "exactly the keys shown", "Numbers are integers".
    if type(output) is not list or len(output) != len(samples):
        return "not a list with one entry per sample"
    for p, row in enumerate(output):
        if type(row) is not dict or row.keys() != KEYS:
            return f"entry {p}: not an object with the right keys"
        if any(type(row[key]) is not int for key in ("time", "samples", "missing")) or type(row["flagged"]) is not bool:
            return f"entry {p}: a field has the wrong type"
        if any(row[key] is not None and type(row[key]) is not int for key in ("mean", "rank")):
            return f"entry {p}: mean and rank must be whole numbers or null"
    # Kind 1, order. "ordered by time, latest first".
    if any(a["time"] < b["time"] for a, b in zip(output, output[1:])):
        return "the entries are not ordered by time, latest first"
    # Kind 2, conserved between input and output. "one entry per sample", "time is the time of the sample".
    if Counter(row["time"] for row in output) != Counter(sample["time"] for sample in samples):
        return "the times of the entries are not the times of the samples"

    rows = _by_sample(samples, output)
    known = [sample["value"] for sample in samples if sample["value"] is not None]
    at = {}
    for i, sample in enumerate(samples):
        at.setdefault(sample["time"], []).append(i)

    for i, row in enumerate(rows):
        where, own = f"sample {i} (time {row['time']})", samples[i]["value"]
        present = row["samples"] - row["missing"]
        # Kind 1, bounds. `missing` is how many of the window's samples are missing.
        if not 0 <= row["missing"] <= row["samples"]:
            return f"{where}: missing is not between 0 and samples"
        # Kind 1, bound. "neither the sample itself nor any other sample with the same time is in it".
        if row["samples"] > len(samples) - len(at[row["time"]]):
            return f"{where}: more samples in the window than there are at other times"
        if row["mean"] is not None:
            # Kind 1, bounds, one direction only. A usable window has at least min_samples samples, at most max_missing
            # missing ones and at least one that is not missing.
            if row["samples"] < data["min_samples"] or row["missing"] > data["max_missing"] or present < 1:
                return f"{where}: a mean for a window that is not usable"
            # Kind 1, bounds. A mean lies between the lowest and the highest value there is.
            if not min(known) <= row["mean"] <= max(known):
                return f"{where}: the mean is outside the range of all values"
        if row["rank"] is not None:
            # Kind 1, one direction only. "A sample has a rank if its value is not missing and its window is usable."
            if own is None or row["mean"] is None:
                return f"{where}: a rank without a value or without a usable window"
            # Kind 1, bounds. The places go from 1 to the number of values, the sample's own included.
            if not 1 <= row["rank"] <= present + 1:
                return f"{where}: the rank is not one of the places"
        if row["flagged"]:
            # Kind 1, one direction only. "A sample that has a rank is flagged if".
            if row["rank"] is None:
                return f"{where}: flagged without a rank"
            # Kind 1, bound, one direction only. A flagged value differs from the rounded mean by `limit` or more.
            if abs(own - row["mean"]) < data["limit"]:
                return f"{where}: flagged, but closer to the mean than the limit"

    # Kind 1, entries against each other. One limit holds for all samples, so none that has a rank and is not flagged is
    # as far from its mean as one that is flagged.
    ranked = [(abs(samples[i]["value"] - row["mean"]), row["flagged"]) for i, row in enumerate(rows) if row["rank"] is not None]
    nearest_flagged = min((far for far, flagged in ranked if flagged), default=None)
    if nearest_flagged is not None and any(far >= nearest_flagged for far, flagged in ranked if not flagged):
        return "a sample is flagged and another, at least as far from its mean, is not"

    # Kind 1, entries against each other. The same needs hold for all windows, so a window with some value, no fewer
    # samples and no more missing ones than a usable window is usable too.
    shapes = {(row["samples"], row["missing"], row["mean"] is not None) for row in rows}
    for size, missing, usable in shapes:
        if not usable and size > missing and any(u and s <= size and m >= missing for s, m, u in shapes):
            return f"a window of {size} samples, {missing} missing, has no mean, but one that meets less has"

    for time, group in at.items():
        first = rows[group[0]]
        for i in group:
            # Kind 1, entries against each other. Samples with the same time have the same window.
            if any(rows[i][key] != first[key] for key in ("samples", "missing", "mean")):
                return f"time {time}: samples with the same time have different windows"
        # Kind 1, entries against each other. In one window every sample with a value has a rank or none has, a higher
        # value never has a later place, and equal values have the same one.
        group = sorted((i for i in group if samples[i]["value"] is not None), key=lambda i: -samples[i]["value"])
        for i, j in zip(group, group[1:]):
            a, b = rows[i]["rank"], rows[j]["rank"]
            if (a is None) != (b is None):
                return f"time {time}: only some of the samples with a value have a rank"
            if a is not None and (a > b or (a != b and samples[i]["value"] == samples[j]["value"])):
                return f"time {time}: the ranks don't follow the values"

    # Kind 1, bounds from one time to the next. A later window holds nothing new but the samples taken since, and a
    # flagged sample is a missing one there.
    times = sorted(at)
    for before, after in zip(times, times[1:]):
        old, new = rows[at[before][0]], rows[at[after][0]]
        gone = sum(samples[i]["value"] is None or rows[i]["flagged"] for i in at[before])
        if new["missing"] > old["missing"] + gone:
            return f"time {after}: more missing samples than can have come in"
        if new["samples"] - new["missing"] > old["samples"] - old["missing"] + len(at[before]) - gone:
            return f"time {after}: more samples that are not missing than can have come in"
    return None


def _by_sample(samples, output):
    """The entries in the order of the input. Equal times are "in the order in which they appear in `samples`"."""
    rows = [None] * len(samples)
    for row, i in zip(output, sorted(range(len(samples)), key=lambda i: (-samples[i]["time"], i))):
        rows[i] = row
    return rows


# ---- changed inputs ----

def changes(data, rng):
    made = [("mirror", _mirror(data, rng)), ("add", _add(data, rng)), ("tighten", _tighten(data, rng))]
    return [(name, changed) for name, changed in made if changed is not None]


def compare(name, data, output, changed, changed_output):
    return {"mirror": _compare_mirror, "add": _compare_add, "tighten": _compare_tighten}[name](
        data, output, changed, changed_output)


def _same_flags(samples, rows, new_rows, span):
    """A test for times: are the samples from t - span up to t flagged alike in both outputs?"""
    differ = {s["time"] for s, a, b in zip(samples, rows, new_rows) if a["flagged"] != b["flagged"]}
    return lambda time: not any(time - span <= other < time for other in differ)


def _mirror(data, rng):
    """New order, all times moved, all values negated and perhaps scaled with the limit, restarts added that cut nothing."""
    samples, span = data["samples"], data["span"]
    times = sorted({sample["time"] for sample in samples})
    restarts = list(data["restarts"])
    idle = []
    if times:
        idle += [times[0], times[-1], times[-1] + 1, times[0] - 1]
        idle += [b for a, b in zip(times, times[1:]) if b - a > span]
        taken = set(times)
        idle += [r + d for r in restarts for d in (-1, 1) if r not in taken and r + d not in taken]
    idle = sorted({r for r in idle if 0 <= r <= LAST} - set(restarts))
    rng.shuffle(idle)
    restarts += idle[:min(rng.randint(1, 3), 20 - len(restarts))]

    everything = times + restarts
    move = 0
    if everything:
        low, high = -min(everything), LAST - max(everything)
        move = rng.choice([low, high, max(low, min(high, rng.randint(-1000, 1000))), rng.randint(low, high)])
    factor = 2 * (len(samples) // 2 + rng.randint(1, 5))
    largest = max([data["limit"]] + [abs(s["value"]) for s in samples if s["value"] is not None])
    if factor * largest > MOST or rng.random() < 0.25:
        factor = 1
    new = [{"time": s["time"] + move, "value": None if s["value"] is None else -factor * s["value"]} for s in samples]
    rng.shuffle(new)
    restarts = [r + move for r in restarts]
    rng.shuffle(restarts)
    return {**data, "samples": new, "restarts": restarts, "limit": factor * data["limit"]}


def _compare_mirror(data, output, changed, changed_output):
    samples = data["samples"]
    if not samples:
        return None
    factor = changed["limit"] // data["limit"]
    move = min(s["time"] for s in changed["samples"]) - min(s["time"] for s in samples)
    # Samples with the same time and value have the same entry, so time and value are enough to find it.
    found = {(s["time"], s["value"]): row
             for s, row in zip(changed["samples"], _by_sample(changed["samples"], changed_output))}
    rows = _by_sample(samples, output)
    new_rows = [found[s["time"] + move, None if s["value"] is None else -factor * s["value"]] for s in samples]
    same_flags = _same_flags(samples, rows, new_rows, data["span"])
    values = Counter(s["value"] for s in samples)
    values_at = Counter((s["time"], s["value"]) for s in samples)
    for sample, row, new in zip(samples, rows, new_rows):
        time, own = sample["time"], sample["value"]
        if not same_flags(time):
            continue
        where = f"reordered, moved by {move}, values times {-factor}: the sample with time {time} and value {own}"
        # Kind 3, new order, shift and restarts without effect. Neither list has an order, only distances in time count, and
        # a restart cuts only samples taken before it out of windows of samples taken after it.
        if any(row[key] != new[key] for key in ("samples", "missing")):
            return f"{where} has another number of samples or missing ones"
        if (row["mean"] is None) != (new["mean"] is None) or (row["rank"] is None) != (new["rank"] is None):
            return f"{where} has a mean or a rank in only one of the two"
        if row["mean"] is None:
            continue
        # Kind 3, scale by a negative factor. The mean scales alike. Its rounding is to the nearest, halves towards zero, so
        # it is less than half a unit too far from zero and at most half a unit too close. (An even factor above the
        # number of samples keeps the rounding of the scaled mean from blurring that.)
        mean, new_mean = row["mean"], -new["mean"]
        if factor == 1:
            if new_mean != mean:
                return f"{where} has a mean that is not the negated one"
        elif mean == 0:
            if 2 * abs(new_mean) > factor:
                return f"{where} has a mean that does not scale"
        elif not -factor < 2 * (new_mean * (1 if mean > 0 else -1) - factor * abs(mean)) <= factor:
            return f"{where} has a mean that does not scale"
        if row["rank"] is None:
            continue
        # Kind 3, the order of the values turned round. Values above become values below. Equal ones count both times,
        # because they "all have the last of the places".
        both = row["rank"] + new["rank"] - (row["samples"] - row["missing"]) - 2
        if not 0 <= both <= values[own] - values_at[time, own]:
            return f"{where} has ranks that don't fit the turned order"
        # Kind 3, scale. Distances scale with the limit, "in either direction". Only a value at exactly the limit can lose its
        # flag, by the finer rounding of the scaled mean.
        if row["flagged"] != new["flagged"]:
            if factor == 1 or new["flagged"] or abs(own - mean) != data["limit"]:
                return f"{where} is flagged in only one of the two"
    return None


def _add(data, rng):
    """One more sample, or two that are at least as high and as low as all others. They come last in the list."""
    samples, span = data["samples"], data["span"]
    room = 200 - len(samples)
    if not samples or not room:
        return None
    times = [sample["time"] for sample in samples]
    known = [sample["value"] for sample in samples if sample["value"] is not None]
    if known and room > 1 and rng.random() < 0.4:
        early = [min(times)] + [r + 1 for r in data["restarts"] if min(times) <= r < max(times)]
        first = rng.choice([rng.choice(early), rng.choice(times)])
        near = [time for time in times if abs(time - first) <= span]
        second = rng.choice([first, rng.choice(near or [first])])
        more = rng.choice([0, 0, 1])
        new = [{"time": first, "value": min(MOST, max(known) + more)},
               {"time": second, "value": max(-MOST, min(known) - more)}]
        rng.shuffle(new)
        trim_over = rng.choice([2, data["trim_over"]])
        return {**data, "samples": samples + new, "trim_over": trim_over}
    ends = [time - span for time in times] + data["restarts"] + [r - 1 for r in data["restarts"]]
    ends = [time for time in ends if min(times) - span <= time < max(times) and time >= 0]
    time = rng.choice(ends) if ends and rng.random() < 0.6 else rng.choice(times)
    value = None
    kind = rng.random()
    if known and kind < 0.4:
        value = rng.choice([max(known) + data["limit"], min(known) - data["limit"]])
        value = max(-MOST, min(MOST, value))
        busy = [t for t in times if sum(t - span <= other < t for other in times) >= data["min_samples"]
                and any(t < other <= t + span for other in times)]
        time = rng.choice(busy or [time])
    elif known and kind < 0.75:
        value = rng.choice(known)
    return {**data, "samples": samples + [{"time": time, "value": value}]}


def _compare_add(data, output, changed, changed_output):
    samples, n = data["samples"], len(data["samples"])
    rows, all_new = _by_sample(samples, output), _by_sample(changed["samples"], changed_output)
    added = list(zip(changed["samples"][n:], all_new[n:]))
    same_flags = _same_flags(samples, rows, all_new, data["span"])
    known = [s["value"] for s in samples if s["value"] is not None]
    trim, new_trim = data["trim_over"], changed["trim_over"]
    for sample, row, new in zip(samples, rows, all_new):
        time, own = sample["time"], sample["value"]
        if not same_flags(time):
            continue
        where = f"samples added {[s for s, _ in added]}: the sample with time {time} and value {own}"
        # Kind 3, an added sample. It is in the windows of the samples up to `span` later, not in those of its own time, and
        # not in those of samples later than a restart that it was taken before. There it counts as one sample, and as a
        # missing one if it has no value or is flagged. Elsewhere it has no effect.
        inside = [(s, r) for s, r in added if s["time"] < time <= s["time"] + data["span"]
                  and not any(s["time"] < restart < time for restart in data["restarts"])]
        extra = [s["value"] for s, r in inside if s["value"] is not None and not r["flagged"]]
        lost = len(inside) - len(extra)
        if new["samples"] - row["samples"] != len(inside) or new["missing"] - row["missing"] != lost:
            return f"{where}: samples and missing don't grow by the added ones"

        present = row["samples"] - row["missing"]
        if row["mean"] is not None and new["mean"] is None:
            # Kind 3, an added missing sample. Only one too many can make a usable window unusable.
            if row["missing"] + lost <= data["max_missing"]:
                return f"{where}: the window is no longer usable, without too many missing samples"
        if row["mean"] is None and new["mean"] is not None and present:
            # Kind 3, an added sample. A window that has a value can become usable only by reaching min_samples.
            if row["samples"] >= data["min_samples"]:
                return f"{where}: the window became usable, though it had enough samples before"
        if row["mean"] is None or new["mean"] is None:
            continue

        # Kind 3, an added value. It takes a place before every value it is not lower than, and a missing one takes none.
        if (row["rank"] is None) != (new["rank"] is None):
            return f"{where}: has a rank in only one of the two"
        if row["rank"] is not None and new["rank"] - row["rank"] != sum(value >= own for value in extra):
            return f"{where}: the rank doesn't move by the added values"

        trimmed, new_trimmed = present > trim, present + len(extra) > new_trim
        if not extra:
            # Kind 3, an added sample without effect. The mean is taken over the values that are not missing.
            if trimmed == new_trimmed and new["mean"] != row["mean"]:
                return f"{where}: the mean changed without a new value"
        elif not trimmed and not new_trimmed:
            # Kinds 2 and 3, totals. Added values change the total by themselves; the slack is what rounding can do.
            count = present + len(extra)
            if abs(2 * (count * new["mean"] - present * row["mean"] - sum(extra))) > count + present:
                return f"{where}: the mean doesn't fit the added values"
        elif not trimmed and len(extra) == 2 and max(extra) >= max(known) and min(extra) <= min(known):
            # Kind 3, two added values without effect. Trimming leaves out one highest and one lowest value, no more.
            if new["mean"] != row["mean"]:
                return f"{where}: the added highest and lowest value are not what trimming leaves out"
        elif len(extra) == 1 and trim == new_trim:
            # Kind 3, an added highest or lowest value. It can't move the mean the other way.
            if (extra[0] >= max(known) and new["mean"] < row["mean"]) or (extra[0] <= min(known) and new["mean"] > row["mean"]):
                return f"{where}: the mean moved away from the added value"
        # Kind 3, an added sample without effect on the mean. Then the flag stays too.
        if new["mean"] == row["mean"] and new["flagged"] != row["flagged"]:
            return f"{where}: the flag changed and the mean didn't"
    return None


def _tighten(data, rng):
    """Some of the four thresholds moved by one."""
    moved = {"limit": data["limit"] + 1, "min_samples": data["min_samples"] + 1, "max_missing": data["max_missing"] - 1,
             "trim_over": data["trim_over"] + 1}
    allowed = {"limit": moved["limit"] <= MOST, "min_samples": moved["min_samples"] <= 200,
               "max_missing": moved["max_missing"] >= 0, "trim_over": moved["trim_over"] <= 200}
    keys = [key for key in moved if allowed[key]]
    if not keys:
        return None
    chosen = [key for key in keys if rng.random() < 0.6] or [rng.choice(keys)]
    return {**data, **{key: moved[key] for key in chosen}}


def _compare_tighten(data, output, changed, changed_output):
    samples = data["samples"]
    rows, new_rows = _by_sample(samples, output), _by_sample(samples, changed_output)
    same_flags = _same_flags(samples, rows, new_rows, data["span"])
    moved = {key for key in ("limit", "min_samples", "max_missing", "trim_over") if data[key] != changed[key]}
    for sample, row, new in zip(samples, rows, new_rows):
        time, own = sample["time"], sample["value"]
        if not same_flags(time):
            continue
        where = f"{', '.join(sorted(moved))} moved by one: the sample with time {time} and value {own}"
        # Kind 3, thresholds without effect on what a window holds.
        if any(row[key] != new[key] for key in ("samples", "missing")):
            return f"{where} has another number of samples or missing ones"
        # Kind 3, min_samples raised or max_missing lowered by one. That can only make windows unusable, and only those
        # with exactly the old min_samples samples or the old max_missing missing ones.
        if row["mean"] is None:
            if new["mean"] is not None:
                return f"{where} has a mean only under the stricter needs"
            continue
        if new["mean"] is None:
            if not ("min_samples" in moved and row["samples"] == data["min_samples"]
                    or "max_missing" in moved and row["missing"] == data["max_missing"]):
                return f"{where} lost its mean, though its window was not at a threshold"
            continue
        # Kind 3, thresholds without effect on the rank, which counts the values that trimming leaves out too.
        if row["rank"] != new["rank"]:
            return f"{where} has another rank"
        # Kind 3, trim_over raised by one. That matters only to windows with exactly one value more than the old one.
        if row["mean"] != new["mean"]:
            if "trim_over" not in moved or row["samples"] - row["missing"] != data["trim_over"] + 1:
                return f"{where} has another mean, though trimming it did not change"
            continue
        # Kind 3, limit raised by one. Only a value that differs from the mean by exactly the old limit loses its flag.
        if row["flagged"] != new["flagged"]:
            if new["flagged"] or "limit" not in moved or abs(own - row["mean"]) != data["limit"]:
                return f"{where} is flagged in only one of the two, though it was not at the limit"
    return None
