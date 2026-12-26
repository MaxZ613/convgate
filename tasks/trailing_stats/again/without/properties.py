"""Properties of right answers for trailing_stats. The kind (1, 2 or 3) and the rule of spec.md stand at each one."""

KEYS = {"time", "samples", "missing", "mean", "rank", "flagged"}
LAST = 2_000_000_000
TOP = 1_000_000

NULL_ADDED = "a missing sample added, min_samples and max_missing one higher"
NEGATED = "values negated, times shifted, lists reversed, one sample made missing"
LOOSER = "values shifted, lists reversed, conditions loosened"
EXTREMES = "a highest and a lowest value added, values scaled"


# ---------------------------------------------------------------- one output

def check(data, output):
    samples = data["samples"]
    # Kind 1, shape: "a list with one entry per sample", "exactly the keys shown", "numbers are integers".
    if type(output) is not list or len(output) != len(samples):
        return "not a list with one entry per sample"
    for entry in output:
        if type(entry) is not dict or set(entry) != KEYS:
            return "an entry without exactly the keys shown"
        if any(type(entry[key]) is not int for key in ("time", "samples", "missing")):
            return "time, samples or missing is not an integer"
        if any(entry[key] is not None and type(entry[key]) is not int for key in ("mean", "rank")):
            return "mean or rank is neither an integer nor null"
        if type(entry["flagged"]) is not bool:
            return "flagged is not true or false"
    # Kind 1, order: "ordered by time, latest first".
    if any(a["time"] < b["time"] for a, b in zip(output, output[1:])):
        return "the entries are not ordered latest first"
    # Kind 2: one entry per sample, so every time occurs as often as in the input.
    if sorted(entry["time"] for entry in output) != sorted(sample["time"] for sample in samples):
        return "the times are not those of the samples"

    groups = {}  # time: [(value, entry)], earliest time first
    for sample, entry in zip(samples, _by_sample(data, output)):
        groups.setdefault(sample["time"], []).append((sample["value"], entry))
    groups = [groups[time] for time in sorted(groups)]

    earlier = earlier_gone = 0  # samples of earlier times, and those of them that are null or reported as flagged
    low = high = None  # of the other earlier values
    before = None  # samples and missing of the group before, and what that group itself adds
    for group in groups:
        reason = _check_entries(data, group) or _check_same_time(data, group)
        if reason:
            return reason
        entry = group[0][1]
        count, missing, mean = entry["samples"], entry["missing"], entry["mean"]
        # Kind 1, bounds: a window "holds earlier samples", and only null and flagged ones are missing.
        if count > earlier:
            return "more samples in a window than there are earlier samples"
        if missing > earlier_gone:
            return "more missing samples in a window than there are earlier missing or flagged ones"
        if count - missing > earlier - earlier_gone:
            return "more values in a window than there are earlier values"
        # Kind 1, bounds: windows only move forward, so one can only gain the samples of the time before.
        if before:
            old_count, old_missing, size, gone = before
            if count > old_count + size or missing > old_missing + gone:
                return "a window gained more than the samples taken since the one before"
            if count - missing > old_count - old_missing + size - gone:
                return "a window gained more values than were taken since the one before"
        # Kind 1, bounds: a mean lies between the lowest and the highest earlier value that is not missing.
        if mean is not None and (low is None or not low <= mean <= high):
            return "a mean outside the range of the earlier values"

        gone = sum(value is None or entry["flagged"] for value, entry in group)
        before = count, missing, len(group), gone
        earlier += len(group)
        earlier_gone += gone
        for value, entry in group:
            if value is not None and not entry["flagged"]:
                low = value if low is None else min(low, value)
                high = value if high is None else max(high, value)
    return None


def _check_entries(data, group):
    for value, entry in group:
        count, missing, mean, rank = entry["samples"], entry["missing"], entry["mean"], entry["rank"]
        # Kind 1, bounds: missing ones are among the samples of the window.
        if not 0 <= missing <= count:
            return "missing is not between 0 and samples"
        # Kind 1, bounds: a mean needs min_samples samples, at most max_missing missing ones, and a value.
        if mean is not None and (count < data["min_samples"] or missing > data["max_missing"] or missing == count):
            return "a mean for a window that is not usable"
        # Kind 1, shape: only a sample with a value and a usable window has a rank, only one with a rank is flagged.
        if rank is not None and (value is None or mean is None):
            return "a rank without a value or a mean"
        if entry["flagged"] and rank is None:
            return "a flagged sample without a rank"
        # Kind 1, bounds: the places go from 1 to the number of values in the window and the sample's own.
        if rank is not None and not 1 <= rank <= count - missing + 1:
            return "a rank outside the places there are"
        # Kind 1, bound: a flagged sample is `limit` or more from the mean.
        if entry["flagged"] and abs(value - mean) < data["limit"]:
            return "a flagged sample closer to the mean than limit"
    return None


def _check_same_time(data, group):
    """Samples of one time have the same window."""
    # Kind 1: same window, so the same samples, missing and mean.
    if len({(entry["samples"], entry["missing"], entry["mean"]) for _, entry in group}) > 1:
        return "two samples of one time have different windows"
    valued = sorted(((value, entry) for value, entry in group if value is not None), key=lambda pair: pair[0])
    # Kind 1: same window, so of the samples with a value all have a rank or none has.
    if len({entry["rank"] is None for _, entry in valued}) > 1:
        return "of two samples of one time with a value only one has a rank"
    if not valued or valued[0][1]["rank"] is None:
        return None
    # Kind 1, order: ranks go "from highest to lowest" value, and equal values share a rank.
    for (value, entry), (other, above) in zip(valued, valued[1:]):
        if above["rank"] > entry["rank"] or value == other and above["rank"] != entry["rank"]:
            return "the ranks of two samples of one time don't fit their values"
    # Kind 1, order: flagging goes by the distance from the mean "in either direction".
    mean = valued[0][1]["mean"]
    flagged = [abs(value - mean) for value, entry in valued if entry["flagged"]]
    others = [value for value, entry in valued if not entry["flagged"]]
    if flagged and any(abs(value - mean) >= min(flagged) for value in others):
        return "a sample is not flagged, but one of the same time that is no farther from the mean is"
    # Kind 1, bound: samples that are not flagged are less than `limit` from one whole number, on either side.
    if others and others[-1] - others[0] > 2 * data["limit"] - 2:
        return "two samples of one time are too far apart for neither to be flagged"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    samples = data["samples"]
    if not samples:
        return []
    made = []
    if len(samples) < 200 and data["min_samples"] < 200 and data["max_missing"] < 200:
        added = {"time": _telling_time(data, rng), "value": None}
        made.append((NULL_ADDED, {**_copy(data), "samples": [added, *_copy(data)["samples"]],
                                  "min_samples": data["min_samples"] + 1, "max_missing": data["max_missing"] + 1}))
    made.append((NEGATED, _negated(data, rng)))
    made.append((LOOSER, _looser(data, rng)))
    if (len(samples) < 199 and data["min_samples"] < 199
            and any(sample["value"] is not None for sample in samples)):
        made.append((EXTREMES, _with_extremes(data, rng)))
    return made


def _copy(data):
    return {**data, "samples": [dict(sample) for sample in data["samples"]], "restarts": list(data["restarts"])}


def _telling_time(data, rng):
    """A time that coincides with window starts, samples and restarts, as far as there are any."""
    times, restarts, span = {sample["time"] for sample in data["samples"]}, set(data["restarts"]), data["span"]
    options = sorted(times | restarts | {time - span for time in times if time >= span})
    rng.shuffle(options)

    def coincidences(time):
        return ((time in times) + (time in restarts) + (time + span in times)
                + any(time < restart <= time + span and restart in times for restart in restarts))

    options.sort(key=coincidences, reverse=True)
    return rng.choice(options[:4])


def _negated(data, rng):
    changed = _copy(data)
    everything = [sample["time"] for sample in changed["samples"]] + changed["restarts"]
    shift = rng.choice([-min(everything), min(rng.randint(1, 1000), LAST - max(everything))])
    valued = [sample for sample in changed["samples"] if sample["value"] is not None]
    if valued:
        middle = sorted(sample["value"] for sample in valued)[len(valued) // 2]
        rng.shuffle(valued)
        valued.sort(key=lambda sample: -abs(sample["value"] - middle))
        rng.choice(valued[:3])["value"] = None
    for sample in changed["samples"]:
        sample["time"] += shift
        if sample["value"] is not None:
            sample["value"] = -sample["value"]
    changed["samples"].reverse()
    changed["restarts"] = [time + shift for time in reversed(changed["restarts"])]
    return changed


def _looser(data, rng):
    changed = _copy(data)
    values = [sample["value"] for sample in changed["samples"] if sample["value"] is not None]
    if values:
        extra = rng.randint(1, 20)
        if sum(values) >= 0:
            shift = max(-max(values) - extra, -TOP - min(values))
        else:
            shift = min(-min(values) + extra, TOP - max(values))
        for sample in changed["samples"]:
            if sample["value"] is not None:
                sample["value"] += shift
    changed["samples"].reverse()
    changed["restarts"].reverse()
    changed.update(min_samples=1, max_missing=200, trim_over=200)
    return changed


def _with_extremes(data, rng):
    changed = _copy(data)
    values = [sample["value"] for sample in changed["samples"] if sample["value"] is not None]
    room = max(data["limit"], *map(abs, values))
    factor = rng.choice([factor for factor in (1, 10, 100, 100) if factor * room <= TOP] or [1])
    for sample in changed["samples"]:
        if sample["value"] is not None:
            sample["value"] *= factor
    times = {sample["time"] for sample in changed["samples"]}
    first, span = min(times), data["span"]
    starts = sorted(time - span for time in times if 0 <= time - span < first)
    time = rng.choice(starts) if starts and rng.random() < 0.5 else first
    added = [{"time": time, "value": factor * max(values)}, {"time": time, "value": factor * min(values)}]
    changed["samples"] = added + changed["samples"]
    changed.update(limit=factor * data["limit"], min_samples=data["min_samples"] + 2, trim_over=2)
    return changed


# ---------------------------------------------------------------- two outputs

def compare(name, data, output, changed, changed_output):
    old, new = _by_sample(data, output), _by_sample(changed, changed_output)
    added = []
    if name in (NEGATED, LOOSER):
        new, new_samples = new[::-1], changed["samples"][::-1]
    else:
        extra = len(changed["samples"]) - len(data["samples"])
        added, new, new_samples = new[:extra], new[extra:], changed["samples"][extra:]
    rows = list(zip(data["samples"], old, new_samples, new))

    # Samples that are missing for later windows in one of the two outputs only. Windows that may hold one are left out
    # where missing, mean, rank and flagged are compared.
    differing = {sample["time"] for sample, a, other, b in rows
                 if (sample["value"] is None or a["flagged"]) != (other["value"] is None or b["flagged"])}
    disturbed = {time: any(time - data["span"] <= other < time for other in differing)
                 for time in {sample["time"] for sample in data["samples"]}}
    gains = {time: bool(added) and _reaches(data, added[0]["time"], time) for time in disturbed}

    for sample, a, other, b in rows:
        time = sample["time"]
        gained = len(added) if gains[time] else 0
        # Kind 3: negating, shifting, scaling and reordering leave the windows as they are. An added sample is in the
        # windows of the samples taken up to `span` later, unless a restart lies between, and in no others.
        if b["samples"] != a["samples"] + gained:
            return f"{name}: samples at time {time} went from {a['samples']} to {b['samples']}"
        if disturbed[time]:
            continue
        reason = COMPARE[name](data, changed, sample, a, other, b, added, gained)
        if reason:
            return f"{name}: at time {time}, {reason}"
    return None


def _reaches(data, start, time):
    return start < time <= start + data["span"] and not any(start < restart < time for restart in data["restarts"])


def _compare_null_added(data, changed, sample, a, other, b, added, gained):
    # Kind 3: "missing ones are counted too", so a window with the added sample has one more sample and one more missing.
    if b["missing"] != a["missing"] + gained:
        return "missing did not change by the added sample"
    # Kind 3: both conditions moved by one as well, so such a window stays usable or not; a missing sample is in neither
    # the mean nor the rank.
    if gained and any(a[key] != b[key] for key in ("mean", "rank", "flagged")):
        return "a missing sample changed mean, rank or flagged"
    # Kind 3: elsewhere only the conditions moved, which has no part in the value of a mean or a rank.
    if a["mean"] is not None and b["mean"] is not None and any(a[key] != b[key] for key in ("mean", "rank", "flagged")):
        return "the conditions for usable windows changed mean, rank or flagged"
    return None


def _compare_negated(data, changed, sample, a, other, b, added, gained):
    # Kind 3: "in the windows of later samples, a flagged sample is a missing one", so making it null changes nothing
    # there. Negating the values doesn't change which are missing.
    if b["missing"] != a["missing"]:
        return "missing changed"
    # Kind 3: highest and lowest swap and halves go "closer to zero" on both sides, so the mean is negated.
    # "A sample whose own value is missing still gets the mean of its window."
    if (a["mean"] is None) != (b["mean"] is None) or a["mean"] is not None and b["mean"] != -a["mean"]:
        return "the mean was not negated"
    if other["value"] is None:
        return None
    # Kind 3: the distance from the mean counts "in either direction".
    if a["flagged"] != b["flagged"] or (a["rank"] is None) != (b["rank"] is None):
        return "flagged changed, or whether there is a rank"
    # Kind 3: the order is turned round and equal values have the last of their places both times, so the two ranks add up
    # to the places plus one, and one more for each equal value in the window.
    if a["rank"] is not None:
        equal = a["rank"] + b["rank"] - (a["samples"] - a["missing"]) - 2
        most = sum(s["value"] == sample["value"] and s["time"] < sample["time"] for s in data["samples"])
        if not 0 <= equal <= most:
            return "the ranks from above and from below don't fit together"
    return None


def _compare_looser(data, changed, sample, a, other, b, added, gained):
    # Kind 3: shifting values and loosening conditions don't change which samples are missing.
    if b["missing"] != a["missing"]:
        return "missing changed"
    # Kind 3: "at least min_samples", "at most max_missing": loosening either has no effect on a window within both.
    if a["samples"] < data["min_samples"] or a["missing"] > data["max_missing"]:
        return None
    if (a["mean"] is None) != (b["mean"] is None):
        return "loosened conditions changed a window that met them before"
    # Kind 3: a shift changes neither the order nor which samples have a value.
    if a["rank"] != b["rank"]:
        return "the rank changed"
    # Kind 3: only "more than trim_over" values are trimmed, so a higher trim_over has no effect on a window with no more
    # than that. The mean moves with the values, but for a half that changes sides of zero.
    if a["mean"] is None or a["samples"] - a["missing"] > data["trim_over"]:
        return None
    shift = next(new["value"] - old["value"] for old, new in zip(data["samples"], reversed(changed["samples"]))
                 if old["value"] is not None)
    slip = b["mean"] - a["mean"] - shift
    if slip not in ((0, 1) if shift < 0 else (-1, 0) if shift > 0 else (0,)):
        return "the mean did not move with the values"
    if slip == 0 and a["flagged"] != b["flagged"]:
        return "flagged changed"
    return None


def _compare_extremes(data, changed, sample, a, other, b, added, gained):
    if any(entry["flagged"] for entry in added):
        return None
    # Kind 3: the added samples have values, and scaling doesn't change which are missing.
    if b["missing"] != a["missing"]:
        return "missing changed"
    values = a["samples"] - a["missing"]
    if not gained or not values:
        return None
    # Kind 3: two more samples and min_samples two higher, so the window stays usable or not.
    if (a["mean"] is None) != (b["mean"] is None):
        return "the window did not stay usable or not"
    # Kind 3: the added highest value takes a place above, the added lowest only counts if it equals the sample's value.
    if (a["rank"] is None) != (b["rank"] is None):
        return "whether there is a rank changed"
    if a["rank"] is not None and b["rank"] != a["rank"] + 1 + (other["value"] == changed["samples"][1]["value"]):
        return "the rank did not change by the added values"
    # Kind 3: "one highest and one lowest value are left out", which makes up for the two added. So a mean that was not
    # trimmed before is only scaled, apart from the rounding of both means.
    factor = changed["limit"] // data["limit"]
    if a["mean"] is not None and values <= data["trim_over"]:
        if abs(b["mean"] - factor * a["mean"]) > (0 if factor == 1 else (factor + 1) / 2):
            return "trimming did not make up for the added highest and lowest value"
        if factor == 1 and a["flagged"] != b["flagged"]:
            return "flagged changed"
    return None


COMPARE = {NULL_ADDED: _compare_null_added, NEGATED: _compare_negated, LOOSER: _compare_looser,
           EXTREMES: _compare_extremes}


def _by_sample(data, output):
    """The entry of each sample. Kind 1, order: latest first, same times "in the order in which they appear"."""
    samples = data["samples"]
    entries = [None] * len(samples)
    for index, entry in zip(sorted(range(len(samples)), key=lambda i: -samples[i]["time"]), output):
        entries[index] = entry
    return entries
