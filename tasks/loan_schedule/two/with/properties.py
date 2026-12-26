"""Properties of a right answer. Each comment gives the kind (1, 2 or 3) and the rule of the spec."""
from calendar import monthrange
from datetime import date, timedelta
from fractions import Fraction
from math import gcd

DAY = timedelta(days=1)
KEYS = {"date", "extra", "interest", "principal", "balance"}
YEAR = 3600000  # rate is in 1/10000 and a year has 360 interest days


def _last(year, month):
    return monthrange(year, month)[1]


def _due(data, n):
    """The due date of payment n, counted from 0."""
    first = date.fromisoformat(data["first_due"])
    years, month = divmod(first.month - 1 + n * data["every"], 12)
    year, month = first.year + years, month + 1
    return date(year, month, min(first.day, _last(year, month)))


def _works(day, holidays):
    return day.weekday() < 5 and day.isoformat() not in holidays


def _rest_of_month(day):
    """The days after `day` in its month."""
    return [day.replace(day=d) for d in range(day.day + 1, _last(day.year, day.month) + 1)]


def check(data, output):
    # Kind 1, "Output": a list of objects with these keys, integers, a date as text. At least 1 and at most `count`.
    if type(output) is not list or not 1 <= len(output) <= data["count"]:
        return "not a list of 1 to count payments"
    for row in output:
        if type(row) is not dict or set(row) != KEYS or type(row["date"]) is not str:
            return "a payment has the wrong keys or no date"
        if any(type(row[key]) is not int or row[key] < 0 for key in KEYS - {"date"}):
            return "an amount is not an integer of at least 0"
    days = [date.fromisoformat(row["date"]) for row in output]
    if any(day.isoformat() != row["date"] for day, row in zip(days, output)):
        return "a date is not written as YYYY-MM-DD"

    for n, day in enumerate(days):
        due = _due(data, n)
        # Kind 1, "Payment dates": a payment is taken on a working day.
        if not _works(day, data["holidays"]):
            return f"payment {n} is not on a working day"
        # Kind 1, "Payment dates": it is in the calendar month of its due date.
        if (day.year, day.month) != (due.year, due.month):
            return f"payment {n} is not in the month of its due date"
        # Kind 1 (a lower bound), "Payment dates": not before the due date if the month has a working day left.
        if day < due and any(_works(other, data["holidays"]) for other in [due, *_rest_of_month(due)]):
            return f"payment {n} is before its due date"

    owed, used = data["principal"], 0
    for n, (day, row) in enumerate(zip(days, output)):
        # Kind 1 (an upper bound), "Interest": a later period has at most 30 days a month. The first has at most 2 more
        # than the calendar has.
        most = 30 * data["every"]
        if n == 0:
            most = (_due(data, 0) - date.fromisoformat(data["start"])).days + 2
        if row["interest"] * YEAR > owed * data["rate"] * most + YEAR // 2:
            return f"payment {n} has too much interest"
        # Kind 2, "Order of events": what was owed is the extra, the principal part and the new balance together.
        if owed != row["extra"] + row["principal"] + row["balance"]:
            return f"payment {n}: the amounts don't add up"
        owed = row["balance"]
        # Kind 1 (an upper bound), "Order of events": no more extra is used than was paid up to this payment date.
        used += row["extra"]
        if used > sum(extra["amount"] for extra in data["extras"] if extra["date"] <= row["date"]):
            return f"payment {n}: more extra is used than was paid by then"
        # Kind 1 (an upper bound), "Principal": the regular part is rounded down, and only payment `count` may repay more.
        if n + 1 < data["count"] and row["principal"] * data["count"] > data["principal"]:
            return f"payment {n} repays more than the regular part"
        # Kind 1, "Order of events": the schedule ends with the first payment after which the balance is 0.
        if (owed == 0) != (n == len(output) - 1):
            return f"payment {n}: the schedule doesn't end where the balance is 0"
    # Kind 1, "Principal": the regular part is the same for the whole loan.
    if len({row["principal"] for row in output[:-1]}) > 1:
        return "the regular part is not the same for all payments"
    return None


# --- changes

def _same(data, rng):
    new = _copy(data)
    if new["extras"] and len(new["extras"]) < 20:
        extra = rng.choice(new["extras"])
        if extra["amount"] > 1:
            part = rng.randint(1, extra["amount"] - 1)
            extra["amount"] -= part
            new["extras"].append({"date": extra["date"], "amount": part})
    end = _due(data, data["count"] - 1)
    after = end.replace(day=_last(end.year, end.month)) + rng.randint(1, 20) * DAY
    if len(new["extras"]) < 20 and after.year < 2100:
        new["extras"].append({"date": after.isoformat(), "amount": rng.choice([1, data["principal"]])})
    due = _due(data, rng.randrange(data["count"]))
    weekend = due + (5 - due.weekday() + rng.randint(0, 1)) * DAY
    if len(new["holidays"]) < 10 and weekend.year < 2100 and weekend.isoformat() not in new["holidays"]:
        new["holidays"].append(weekend.isoformat())
    rng.shuffle(new["extras"])
    rng.shuffle(new["holidays"])
    return "same", new


def _rate(data, rng):
    rate = data["rate"]
    if not 0 < rate <= 1500:
        return None
    exact = YEAR // gcd(YEAR, _unit(data) * rate)
    times = exact if 2 <= exact <= 3000 // rate else rng.randint(2, 3000 // rate)
    return "rate", {**_copy(data), "rate": rate * times}


def _unit(data):
    """Every balance of this loan is a multiple of this."""
    return gcd(data["principal"], data["principal"] // data["count"], *(extra["amount"] for extra in data["extras"]))


def _extra(data, rng):
    if len(data["extras"]) == 20:
        return None
    n = min(rng.randrange(data["count"]), rng.randrange(data["count"]))
    due = _due(data, n)
    near = next((day for day in [due, *_rest_of_month(due)] if _works(day, data["holidays"])), None)
    if near is None:
        near = next(due - d * DAY for d in range(1, 31) if _works(due - d * DAY, data["holidays"]))
    day = rng.choice([near, near, near, near, near, near - DAY, near + DAY, due, due - rng.randint(1, 20) * DAY])
    day = max(day, date.fromisoformat(data["start"]) + DAY)
    if day.year > 2099:
        return None
    regular = data["principal"] // data["count"]
    amount = rng.choice([rng.randint(1, regular), regular, regular * 2 // 3, regular * 2 + 1, data["principal"] // 2, data["principal"]])
    amount = min(max(amount, 1), 10**9)
    new = _copy(data)
    new["extras"].insert(rng.randint(0, len(new["extras"])), {"date": day.isoformat(), "amount": amount})
    return f"extra {day.isoformat()} {amount}", new


def _holiday(data, rng):
    new = _copy(data)
    for _ in range(min(rng.randint(1, 4), 10 - len(new["holidays"]))):
        due = _due(data, rng.randrange(data["count"]))
        free = [day for day in [due, *_rest_of_month(due)] if _works(day, new["holidays"])]
        free = free or [day for day in _rest_of_month(due.replace(day=1)) if day < due and _works(day, new["holidays"])][-1:]
        if free:
            new["holidays"].insert(0, rng.choice([free[0], free[0], free[0], free[-1]]).isoformat())
    return ("holiday", new) if len(new["holidays"]) > len(data["holidays"]) else None


def _start(data, rng):
    start = date.fromisoformat(data["start"])
    last = start.day == _last(start.year, start.month)
    found = []
    for back in range(1, 13):
        years, month = divmod(start.month - 1 - back, 12)
        year, month = start.year + years, month + 1
        if year < 2000:
            break
        end = _last(year, month)
        if last or start.day == 30:
            found += [(30 * back, date(year, month, end))] * (4 if month == 2 else 1)
        elif start.day < end:
            found.append((30 * back, date(year, month, start.day)))
    if start.day == 31:
        found += [(0, start.replace(day=30))] * 4
    if start.day >= 30:
        found += [(2 if data["first_due"].endswith("31") else 1, start.replace(day=29))] * 6
    elif not last and start.day > 1:
        found += [(1, start - DAY)] * 3
    if not found:
        return None
    more, day = rng.choice(found)
    return f"start {more}", {**_copy(data), "start": day.isoformat()}


def _first_due(data, rng):
    first = date.fromisoformat(data["first_due"])
    year, month = first.year + first.month // 12, first.month % 12 + 1
    end = year * 12 + month - 1 + (data["count"] - 1) * data["every"]
    if first.day > _last(year, month) or end >= 2100 * 12:
        return None
    if any(extra["date"][:7] <= f"{year}-{month:02}" for extra in data["extras"]):
        return None
    return "first_due", {**_copy(data), "first_due": date(year, month, first.day).isoformat()}


def _rest(data, rng):
    count, regular = data["count"], data["principal"] // data["count"]
    wanted = int(data["first_due"][8:])
    found = []
    for n in range(1, count):
        before, due, left = _due(data, n - 1), _due(data, n), data["principal"] - n * regular
        if any(extra["date"][:7] <= before.isoformat()[:7] for extra in data["extras"]):
            break
        if due.day == wanted and left >= 10000 and left // (count - n) == regular:
            found += [(n, before, due, left)] * (6 if before.day != wanted else 1)
    if not found:
        return None
    n, before, due, left = rng.choice(found)
    return f"rest {n}", {**_copy(data), "principal": left, "start": before.isoformat(), "first_due": due.isoformat(),
                         "count": count - n}


def _copy(data):
    return {**data, "holidays": list(data["holidays"]), "extras": [dict(extra) for extra in data["extras"]]}


def changes(data, rng):
    makers = [_same, _rate, _rate, _extra, _extra, _holiday, _start, _rest, _first_due]
    rng.shuffle(makers)
    found = {}
    for make in makers:
        if len(found) < 3 and make not in found and (made := make(data, rng)):
            found[make] = made
    return list(found.values())


# --- compare

def _without(rows, key):
    return [{name: value for name, value in row.items() if name != key} for row in rows]


def _more_days(data, row, new_row, days):
    """Whether the interest of the first payment grew by that of `days` days, on what can have been owed then."""
    grown = (new_row["interest"] - row["interest"]) * YEAR
    each = data["rate"] * days
    return (data["principal"] - row["extra"]) * each - YEAR <= grown <= data["principal"] * each + YEAR


def compare(name, data, output, changed, changed_output):
    kind, *values = name.split()
    if kind == "same":
        # Kind 3, "Input" and "Order of events": the order of the lists has no effect, nor has an extra payment paid in two
        # parts on its date, one after the last payment date, or a holiday on a weekend.
        return None if output == changed_output else "a change without effect changed the answer"
    if kind == "rate":
        return _compare_rate(data, output, changed, changed_output)
    if kind == "extra":
        return _compare_extra(output, changed_output, values[0], int(values[1]))
    if kind == "holiday":
        return _compare_holiday(data, output, changed, changed_output)
    if kind == "start":
        # Kind 3, "Interest days": the start counts only for the first interest. One month earlier is 30 days more, with
        # the last day of a month as day 30. In one month, day 31 counts as day 30, and day 29 is 1 day before day 30, or 2
        # days if the due date is a 31st, which then stays 31.
        if _without(output[:1], "interest") + output[1:] != _without(changed_output[:1], "interest") + changed_output[1:]:
            return "an earlier start changed more than the first interest"
        if not _more_days(data, output[0], changed_output[0], int(values[0])):
            return "an earlier start changed the first interest by the wrong number of days"
    if kind == "first_due":
        # Kind 3, "Interest days": a first due date one month later, on the same day, is 30 days more.
        if not _more_days(data, output[0], changed_output[0], 30):
            return "a first due date a month later changed the first interest by the wrong number of days"
    if kind == "rest":
        # Kind 3, "Due dates", "Interest days" and "Principal": the loan taken up again at a due date, with what is still
        # owed, goes on with the same payments, as each period runs from due date to due date.
        if output[int(values[0]):] != changed_output:
            return "the rest of the loan is not the same as a loan of its own"
    return None


def _compare_rate(data, output, changed, changed_output):
    # Kind 3, "Amount": the rate has an effect on the interest only.
    if _without(output, "interest") != _without(changed_output, "interest"):
        return "another rate changed more than the interest"
    times = changed["rate"] // data["rate"]
    exact = _unit(data) * changed["rate"] % YEAR == 0
    for row, new_row in zip(output, changed_output):
        # Kind 3, "Amount": the interest grows in proportion to the rate, apart from one rounding on each side.
        if abs(times * row["interest"] - new_row["interest"]) * 2 > times + 1:
            return "the interest is not in proportion to the rate"
        # Kind 3, "Amount": if the higher rate gives whole cents, the lower one gives that part of it, rounded once, an
        # exact half to the even cent.
        if exact and row["interest"] != round(Fraction(new_row["interest"], times)):
            return "the interest is not rounded to the nearest cent, a half to the even one"
    return None


def _compare_extra(output, changed_output, day, amount):
    n = sum(row["date"] < day for row in output)
    # Kind 3, "Order of events": an extra payment has no effect on earlier payments, and none at all after the last one.
    if output[:n] != changed_output[:n] or n == len(output) and output != changed_output:
        return "an extra payment changed an earlier payment"
    if n == len(output):
        return None
    if len(changed_output) <= n:
        return "an extra payment removed the payment it belongs to"
    row, new_row = output[n], changed_output[n]
    owed = row["extra"] + row["principal"] + row["balance"]
    # Kind 3, "Order of events": it is added to `extra` of the first payment on or after its date, up to what is owed.
    if new_row["extra"] != min(row["extra"] + amount, owed):
        return "an extra payment is not added to the extra of its payment"
    # Kind 3, "Order of events": one on the payment date is taken off after the interest is worked out.
    if day == row["date"] and new_row["interest"] != row["interest"]:
        return "an extra payment on the payment date changed the interest of that payment"
    if new_row["interest"] > row["interest"]:
        return "an extra payment raised the interest"
    # Kind 3, "Order of events": one before the payment date lowers the balance that the interest is worked out on.
    if day < row["date"] and row["extra"] == 0 and not _in_proportion(row, owed, new_row, max(owed - amount, 0)):
        return "the interest is not in proportion to the balance after an extra payment"
    for i in range(n, min(len(output), len(changed_output))):
        row, new_row = output[i], changed_output[i]
        # Kind 3, "Payment dates": an extra payment has no effect on them.
        if row["date"] != new_row["date"]:
            return "an extra payment changed a payment date"
        # Kind 3, "Principal": the regular part stays the same for the whole loan.
        if i < min(len(output), len(changed_output)) - 1 and row["principal"] != new_row["principal"]:
            return "an extra payment changed the regular part"
        # Kind 3, "Amount": the interest of a period is in proportion to the balance.
        if i > n and row["extra"] == new_row["extra"] == 0:
            if not _in_proportion(row, output[i - 1]["balance"], new_row, changed_output[i - 1]["balance"]):
                return "the interest is not in proportion to the balance"
    return None


def _in_proportion(row, owed, new_row, new_owed):
    """With half a cent of rounding on each side."""
    return 2 * abs(new_row["interest"] * owed - row["interest"] * new_owed) <= owed + new_owed


def _compare_holiday(data, output, changed, changed_output):
    added = set(changed["holidays"]) - set(data["holidays"])
    clear = True
    for row, new_row in zip(output, changed_output):
        old, new = date.fromisoformat(row["date"]), date.fromisoformat(new_row["date"])
        # Kind 3, "Payment dates": a new holiday has no effect on a payment on another day.
        if row["date"] not in added:
            if old != new:
                return "a new holiday moved a payment of another day"
            continue
        # Kind 3, "Payment dates": a payment on the new holiday moves to the next working day, or back if that is in
        # another month.
        low, high = min(old, new), max(old, new)
        if any(_works(low + d * DAY, changed["holidays"]) for d in range(1, (high - low).days)):
            return "a payment on a new holiday passed over a working day"
        if new < old and any(_works(day, changed["holidays"]) for day in _rest_of_month(old)):
            return "a payment on a new holiday moved back although a working day follows in the month"
        clear = clear and not any(low.isoformat() <= extra["date"] <= high.isoformat() for extra in data["extras"])
    # Kind 3, "Interest days" and "Order of events": moved payment dates have no effect on the amounts if no extra payment
    # is dated in between, as interest runs from due date to due date.
    if clear and _without(output, "date") != _without(changed_output, "date"):
        return "a new holiday changed the amounts"
    return None
