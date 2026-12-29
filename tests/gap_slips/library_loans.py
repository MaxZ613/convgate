"""Made-up slips for the gap of library_loans: each is the first reference with a few lines changed."""
from pathlib import Path

SOURCE = (Path(__file__).parents[2] / "tasks" / "library_loans" / "check.py").read_text(encoding="utf-8")
DATES = '    closed, opened = set(data["closed_dates"]), set(data["open_dates"])\n'


def _slip(name, *changes):
    source = SOURCE
    for old, new in changes:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    space = {}
    exec(source, space)
    solve = space["reference"]
    solve.__name__ = name
    return solve


CUT = '    {0} = {{day for day in {0} if day <= data["today"]}}\n'
no_exceptions_after_today = _slip("no_exceptions_after_today", (DATES, DATES + CUT.format("closed") + CUT.format("opened")))
no_closed_dates_after_today = _slip("no_closed_dates_after_today", (DATES, DATES + CUT.format("closed")))
no_open_dates_after_today = _slip("no_open_dates_after_today", (DATES, DATES + CUT.format("opened")))
# Only a check-in is looked up without the exceptions after `today`; due dates are right.
check_in_by_weekday = _slip("check_in_by_weekday", (
    '            last = next_open(date.fromisoformat(loan["returned"]))\n',
    '            last = date.fromisoformat(loan["returned"])\n'
    '            while not (is_open(last) if last <= today else last.isoweekday() not in data["closed_weekdays"]):\n'
    '                last += DAY\n'))

SLIPS = {"after_today": [no_exceptions_after_today, no_closed_dates_after_today, no_open_dates_after_today, check_in_by_weekday]}
