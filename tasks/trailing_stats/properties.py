"""What must hold for any right answer to trailing_stats, without knowing the answer."""
from itertools import groupby

LAST, LARGEST = 2 * 10**9, 10**6
KEYS = {"time", "samples", "missing", "mean", "rank", "flagged"}


def _in_output_order(data):
    """The samples as the output lists them: latest first, those of the same time as in the input."""
    return sorted(data["samples"], key=lambda sample: -sample["time"])


def check(data, output):
    # Kind 1 (shape): one entry per sample, with exactly the keys and types of the spec.
    if type(output) is not list or len(output) != len(data["samples"]):
        return "not one entry per sample"
    for i, row in enumerate(output):
        if type(row) is not dict or row.keys() != KEYS:
            return f"entry {i}: not an object with the right keys"
        if (any(type(row[key]) is not int for key in ("time", "samples", "missing")) or type(row["flagged"]) is not bool
                or any(row[key] is not None and type(row[key]) is not int for key in ("mean", "rank"))):
            return f"entry {i}: a value of the wrong type"
    samples = _in_output_order(data)
    times = [sample["time"] for sample in data["samples"]]
    values = [sample["value"] for sample in data["samples"] if sample["value"] is not None]
    for i, (row, sample) in enumerate(zip(output, samples)):
        # Kind 1 (order): "ordered by time, latest first".
        if row["time"] != sample["time"]:
            return f"entry {i}: not in the order of time, latest first"
        # Kind 1 (bounds): the missing samples are some of the window's.
        if not 0 <= row["missing"] <= row["samples"]:
            return f"entry {i}: more missing samples than samples"
        # Kind 1 (bound): a window holds only earlier samples, none from before a restart that came before the sample.
        since = max([restart for restart in data["restarts"] if restart < row["time"]], default=0)
        if row["samples"] > sum(since <= time < row["time"] for time in times):
            return f"entry {i}: more samples than were taken before it and since the last restart"
        present = row["samples"] - row["missing"]
        if row["mean"] is not None:
            # Kind 1 (bounds): a mean needs a usable window, and lies within the values of the input.
            if not present or row["samples"] < data["min_samples"] or row["missing"] > data["max_missing"]:
                return f"entry {i}: a mean, but the window is not usable"
            if not min(values) <= row["mean"] <= max(values):
                return f"entry {i}: the mean is outside the values"
        if row["rank"] is not None:
            # Kind 1 (bounds): only a sample with a value and a usable window has a rank, one of the places there are.
            if sample["value"] is None or row["mean"] is None or not 1 <= row["rank"] <= present + 1:
                return f"entry {i}: an impossible rank"
        # Kind 1: only a sample with a rank is flagged.
        elif row["flagged"]:
            return f"entry {i}: flagged without a rank"
    # Kind 1 (relations inside the output): samples of the same time have the same window, as no sample is in the window of
    # another of the same time. So they share its numbers, and a higher value never has a later rank.
    for time, group in groupby(zip(samples, output), key=lambda pair: pair[0]["time"]):
        group = list(group)
        if len({(row["samples"], row["missing"], row["mean"]) for _, row in group}) > 1:
            return f"time {time}: different windows for samples of the same time"
        ranked = sorted((-sample["value"], row["rank"]) for sample, row in group if row["rank"] is not None)
        if any(a[1] > b[1] or (a[0] == b[0] and a[1] != b[1]) for a, b in zip(ranked, ranked[1:])):
            return f"time {time}: ranks against the order of the values"
        if len({row["rank"] is None for sample, row in group if sample["value"] is not None}) > 1:
            return f"time {time}: only some samples with a value have a rank"
    return None


def changes(data, rng):
    if not data["samples"]:
        return []
    made = [("same", _same(data, rng)), ("negated", _negated(data)), _late(data, rng)]
    return [(name, changed) for name, changed in made if changed and _fits(changed)]


def _fits(data):
    return (len(data["samples"]) <= 200 and len(data["restarts"]) <= 20 and len(set(data["restarts"])) == len(data["restarts"])
            and data["span"] <= 10**6 and all(0 <= time <= LAST for time in data["restarts"])
            and all(0 <= sample["time"] <= LAST and abs(sample["value"] or 0) <= LARGEST for sample in data["samples"]))


def _same(data, rng):
    """Another order, origin and unit of time; restarts and samples that no window can notice."""
    stretch, times = rng.choice([1, 1, 2, 3]), [sample["time"] for sample in data["samples"]]
    span = data["span"] * stretch
    move = span + 5 + rng.randint(0, 50) - min(times + data["restarts"]) * stretch

    def at(time):
        return time * stretch + move

    samples = [{"time": at(sample["time"]), "value": sample["value"]} for sample in data["samples"]]
    rng.shuffle(samples)
    first, last = at(min(times)), at(max(times))
    samples.insert(rng.randint(0, len(samples)), {"time": first - span - 1, "value": rng.randint(-50, 50)})
    samples.append({"time": last, "value": rng.choice([None, rng.randint(-5, 5)])})
    restarts = {at(time) for time in data["restarts"]} | {first, last, first - 1, last + rng.randint(1, 3)}
    restarts = list(restarts)
    rng.shuffle(restarts)
    return data | {"samples": samples, "restarts": restarts, "span": span}


def _negated(data):
    return data | {"samples": [{"time": sample["time"], "value": None if sample["value"] is None else -sample["value"]}
                               for sample in data["samples"]]}


def _late(data, rng):
    """After all other samples: a block at one time, five probes at one later time, and a last sample after those."""
    latest, span, limit = max(sample["time"] for sample in data["samples"]), data["span"], data["limit"]
    kind = rng.choice(["late level", "late level", "late outlier", "late halfway"])
    if kind == "late outlier":
        present = data["trim_over"] + 1
    elif kind == "late halfway":
        present = 2 * rng.randint(1, 3)
        if present > data["trim_over"] and present < 4:
            present = 4
    else:
        present = rng.choice([1, 1, 2, 3])  # few, so that the missing ones are needed to reach `min_samples`
    missing = rng.choice([data["max_missing"], data["max_missing"], rng.randint(0, data["max_missing"])])
    missing += max(0, min(data["min_samples"] - present - missing, data["max_missing"] - missing))
    if present + missing < data["min_samples"]:
        short = data["min_samples"] - present - missing
        present += short if kind == "late level" else (short + 1) // 2 * 2
    level = rng.choice([-20, -7, -1, 0, 1, 6, 30])
    values = [level] * present
    if kind == "late outlier":
        values[0] += rng.choice([-1, 1]) * (500 + limit)
    if kind == "late halfway":
        other = level + 1 if level >= 0 else level - 1  # `level` is the one closer to zero
        values[: present // 2] = [other] * (present // 2)
    values += [None] * missing
    rng.shuffle(values)

    restarts = [restart for restart in data["restarts"] if restart <= latest]
    if rng.random() < 0.5:  # cut off by a restart, with the block at the time of the restart or right after it
        block = latest + 1 + rng.randint(1, 5)
        restarts.append(block - 1)
    else:  # out of reach of the span; a restart at the time of the block cuts nothing off
        block = latest + span + rng.randint(1, 5)
        restarts += [block] if rng.random() < 0.5 else []
    probe = block + rng.choice([span, span, rng.randint(1, span)])
    if rng.random() < 0.5 and probe not in restarts:
        restarts.append(probe)  # a restart at the very time of the probes doesn't cut their windows
    added = [{"time": block, "value": value} for value in values]
    added += [{"time": probe, "value": value} for value in (level + limit, level - limit, level + limit - 1, level, None)]
    added.append({"time": max(probe + 1, block + span + 1), "value": level})
    return kind, data | {"samples": data["samples"] + added, "restarts": restarts}


def compare(name, data, output, changed, changed_output):
    if name == "same":
        # Kind 3: the order of samples and restarts, a shift of all times and a longer unit of time change nothing. Nor do a
        # sample more than `span` before all others, one at the latest time, and restarts at or before the first sample or
        # at or after the last (samples taken at the time of a restart are not cut off, and don't have their windows cut).
        times = [sample["time"] for sample in data["samples"]]
        first, last = min(times), max(times)
        stretch = changed["span"] // data["span"]
        move = max(sample["time"] for sample in changed["samples"]) - last * stretch
        new = {(sample["time"], sample["value"]): row for sample, row in zip(_in_output_order(changed), changed_output)}
        for sample, row in zip(_in_output_order(data), output):
            time = sample["time"] * stretch + move
            if new[time, sample["value"]] != row | {"time": time}:
                return f"same: the entry for {sample} changed"
        return None
    if name == "negated":
        for i, (old, new) in enumerate(zip(output, changed_output)):
            # Kind 3: rounding halves towards zero, the trimming and the limit in either direction all treat both signs alike.
            if any(old[key] != new[key] for key in ("samples", "missing", "flagged")):
                return f"negated: entry {i} is not the same window or flag"
            if new["mean"] != (None if old["mean"] is None else -old["mean"]) or (old["rank"] is None) != (new["rank"] is None):
                return f"negated: entry {i} has another mean, or a rank came or went"
            # Kind 3 (a bound): each value of the window is at or above the own one in one of the two orders, and equal ones
            # in both, as they have the last of their places. So the two ranks add up to at least the values + 2.
            if old["rank"] is not None and old["rank"] + new["rank"] < old["samples"] - old["missing"] + 2:
                return f"negated: the ranks of entry {i} are too small"
        return None
    if name.startswith("late "):
        added = changed["samples"][len(data["samples"]):]
        block, probes, level = added[:-6], changed_output[1:6], added[-1]["value"]
        # Kind 3: later samples have no effect on earlier ones.
        if changed_output[len(added):] != output:
            return "late: samples added after all others changed the entries of earlier ones"
        # Kind 3: the block is cut off from what came before (by a restart, or by lying more than `span` later).
        if any(row["samples"] for row in changed_output[6:len(added)]):
            return "late: the block's windows are not empty"
        # Kind 3: the probes' windows hold exactly the block. "From t - span up to t", and a restart at the time of the block
        # or of the probes cuts nothing off.
        if any((row["samples"], row["missing"]) != (len(block), sum(s["value"] is None for s in block)) for row in probes):
            return "late: the probes' windows don't hold just the block"
        # Kind 3: the mean of equal values is that value; trimming leaves out a lone outlier when there is one value more than
        # `trim_over`; and halfway between two whole numbers the mean is the one closer to zero.
        if any(row["mean"] != level for row in probes):
            return f"late: the mean of the added block is not {level}"
        # Kind 3: a sample is flagged at a distance of `limit` or more on either side, and not at `limit` - 1 or 0.
        if [row["flagged"] for row in probes] != [True, True, False, False, False]:
            return "late: wrong flags around the limit"
        # Kind 3: equal values all have the last of the places they take up together.
        if name == "late level" and probes[3]["rank"] != 1 + sum(s["value"] is not None for s in block):
            return "late: a value equal to all others doesn't have the last place"
        # Kind 3: the last sample's window holds the five probes and not the block; the two flagged ones count as missing.
        if (changed_output[0]["samples"], changed_output[0]["missing"]) != (5, 3):
            return "late: the last window should hold the five probes, with the flagged ones missing"
        return None
    return None
