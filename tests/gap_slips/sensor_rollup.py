"""Made-up slips for the gap of sensor_rollup: the position of the percentile from floats."""
import math

from convgate.task import TASKS, load_module

REFERENCE = load_module(TASKS / "sensor_rollup" / "check.py").reference


def _with_position(data, position):
    """The right answer but for the summary, which is the value at position(percentile, n)."""
    answer = REFERENCE(data)
    measured = sorted(row["value"] for row in answer["intervals"] if row["readings"])
    if measured:
        answer["summary"] = measured[position(data["percentile"], len(measured)) - 1]
    return answer


def share_first(data):
    return _with_position(data, lambda percentile, n: math.ceil(percentile / 100 * n))


def count_first(data):
    return _with_position(data, lambda percentile, n: math.ceil(n / 100 * percentile))


def always_one_up(data):
    """Rounds up by cutting off and adding 1, also when the position is whole. The highest value stays the highest."""
    return _with_position(data, lambda percentile, n: min(n, percentile * n // 100 + 1))


SLIPS = {"whole_position": [share_first, count_first, always_one_up]}
