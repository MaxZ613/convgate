"""Made-up slips for the gap of cohort_retention: the rate in basis points from floats."""
import math

from convgate.task import TASKS, load_module

REFERENCE = load_module(TASKS / "cohort_retention" / "check.py").reference


def _with_rate(data, rate):
    """The right answer but for the rates, which are rate(retained, observed)."""
    answer = REFERENCE(data)
    for cohort in answer:
        for entry in cohort["retention"]:
            if entry["observed"]:
                entry["rate"] = rate(entry["retained"], entry["observed"])
    return answer


def share_first(data):
    return _with_rate(data, lambda retained, observed: int(retained / observed * 10000))


def percent_of_percent(data):
    return _with_rate(data, lambda retained, observed: math.floor(retained / observed * 100 * 100))


def percent_first(data):
    return _with_rate(data, lambda retained, observed: int(100 * retained / observed * 100))


SLIPS = {"whole_rate": [share_first, percent_of_percent, percent_first]}
