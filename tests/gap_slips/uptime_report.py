"""Made-up slips for the gaps of uptime_report. Reports decades apart are about memory and time, so REACHES asks only for the distance."""
import calendar
import math
from datetime import datetime, timedelta

from convgate.task import TASKS, load_module

REFERENCE = load_module(TASKS / "uptime_report" / "check.py").reference


def _with_share(data, share):
    """The right answer but for the availabilities, which are share(service time, down time)."""
    answer = REFERENCE(data)
    service_sum = down_sum = 0
    for row in answer["months"]:
        year, month = map(int, row["month"].split("-"))
        service = calendar.monthrange(year, month)[1] * 1440 - row["excused"]
        row["availability"] = share(service, row["down"]) if service else None
        service_sum, down_sum = service_sum + service, down_sum + row["down"]
    answer["overall"] = share(service_sum, down_sum) if service_sum else None
    return answer


def as_in_the_spec(data):
    return _with_share(data, lambda service, down: int((service - down) / service * 100000))


def one_minus_share(data):
    return _with_share(data, lambda service, down: math.floor(100000 * (1 - down / service)))


def percent_first(data):
    return _with_share(data, lambda service, down: int((service - down) / service * 100 * 1000))


def overall_null_too(data):
    """A month without availability leaves the report without one."""
    answer = REFERENCE(data)
    if any(row["availability"] is None for row in answer["months"]):
        answer["overall"] = None
    return answer


def null_in_a_sum(data):
    """The overall figure from the months' own figures: adding a null crashes."""
    answer = REFERENCE(data)
    if len(answer["months"]) > 1:
        sum(row["availability"] for row in answer["months"])
    return answer


def no_guard_for_months(data):
    """Only the overall figure is guarded against a service time of 0."""
    answer = REFERENCE(data)
    for row in answer["months"]:
        year, month = map(int, row["month"].split("-"))
        service = calendar.monthrange(year, month)[1] * 1440 - row["excused"]
        row["availability"] = (service - row["down"]) * 100000 // service
    return answer


def decades_apart(data):
    """90 years of minutes: 47 million cells, about 380 MB for one plain list."""
    form = "%Y-%m-%d %H:%M"
    first = min(datetime.strptime(report["start"], form) for report in data["reports"])
    last = max(datetime.strptime(report["end"], form) for report in data["reports"])
    return last - first > timedelta(days=90 * 365)


SLIPS = {
    "whole_share": [as_in_the_spec, one_minus_share, percent_first],
    "planned_month": [overall_null_too, null_in_a_sum, no_guard_for_months],
}
REACHES = {"decades": decades_apart}
