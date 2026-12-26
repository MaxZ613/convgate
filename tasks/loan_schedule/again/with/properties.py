"""What must hold for every right answer. The kinds are those of the brief: 1 a fact, 2 a total, 3 a known change."""
from calendar import monthrange
from copy import deepcopy
from datetime import date, timedelta
from math import gcd

DAY = timedelta(days=1)
KEYS = {"date", "extra", "interest", "principal", "balance"}
AMOUNTS = ("extra", "principal", "balance")
YEAR = 3600000  # basis points times days: balance * rate * days / YEAR is the interest


def _last(day):
    return monthrange(day.year, day.month)[1]


def _due(data, n):
    """The due date of payment n, counted from 0. Only used to place a change, and for the months of the payments."""
    first = date.fromisoformat(data["first_due"])
    years, month = divmod(first.month - 1 + n * data["every"], 12)
    year, month = first.year + years, month + 1
    return date(year, month, min(first.day, monthrange(year, month)[1]))


def _fits(data):
    first = date.fromisoformat(data["first_due"])
    return first.year * 12 + first.month - 1 + (data["count"] - 1) * data["every"] < 2100 * 12


def _open(day, data):
    return day.weekday() < 5 and day.isoformat() not in data["holidays"]


def _owed(data, output, i):
    return output[i - 1]["balance"] if i else data["principal"]


# --- one output ---

def check(data, output):
    # Kind 1, "Output": a list of objects with these keys, whole amounts, none below 0.
    if type(output) is not list or not 1 <= len(output) <= data["count"]:
        return "not a list of 1 to count payments"
    for i, row in enumerate(output):
        if type(row) is not dict or set(row) != KEYS or type(row["date"]) is not str:
            return f"payment {i}: not an object with the right keys"
        if any(type(row[key]) is not int or row[key] < 0 for key in KEYS - {"date"}):
            return f"payment {i}: an amount is not a whole number from 0"
        if date.fromisoformat(row["date"]).isoformat() != row["date"]:
            return f"payment {i}: the date is not written as YYYY-MM-DD"
    return _dates(data, output) or _balances(data, output) or _extra_totals(data, output) or _interest_bounds(data, output)


def _dates(data, output):
    first = date.fromisoformat(data["first_due"])
    for i, row in enumerate(output):
        day, due = date.fromisoformat(row["date"]), _due(data, i)
        # Kind 1, "Payment dates": a payment is taken on a working day.
        if not _open(day, data):
            return f"payment {i}: {day} is not a working day"
        # Kind 1, "Payment dates": a payment is taken in the calendar month of its due date.
        if (day.year, day.month) != (due.year, due.month):
            return f"payment {i}: {day} is not in the month it is due"
        # Kind 1, "Payment dates": a bound on one side. A date before the agreed day of the month is only possible if the
        # rest of the month has no working day.
        if day.day < first.day and any(_open(day.replace(day=d), data) for d in range(first.day, _last(day) + 1)):
            return f"payment {i}: {day} is too early in the month"
    return None


def _balances(data, output):
    for i, row in enumerate(output):
        # Kind 2, "Order of events": what is owed goes down by exactly the extra payments used and the principal part.
        if _owed(data, output, i) != row["extra"] + row["principal"] + row["balance"]:
            return f"payment {i}: the balance does not add up"
        # Kind 1, "Order of events": the schedule ends with the first payment after which the balance is 0.
        if (row["balance"] == 0) != (i == len(output) - 1):
            return f"payment {i}: the balance must be 0 after the last payment and only then"
    # Kind 1, "Principal": the principal part is the same for the whole loan, and only payment `count` can be larger.
    part = output[0]["principal"]
    if any(row["principal"] != part for row in output[:-1]):
        return "the principal parts before the last payment differ"
    if 1 < len(output) < data["count"] and output[-1]["principal"] > part:
        return "the last principal part is larger, though it isn't payment number count"
    # Kind 1, "Principal": a bound on one side. It is rounded down, so `count` parts are never more than the principal.
    if len(output) < data["count"] or len(output) > 1:
        if part * data["count"] > data["principal"]:
            return "the principal part is too large"
    return None


def _extra_totals(data, output):
    used = 0
    for i, row in enumerate(output):
        used += row["extra"]
        # Kind 1, "Order of events": a bound. No extra payment is used at a payment date before its own date.
        paid = sum(extra["amount"] for extra in data["extras"] if extra["date"] <= row["date"])
        if used > paid:
            return f"payment {i}: more extra payments are used than were made by then"
        # Kind 2, "Order of events": nothing is ignored while something is owed, so the total used up to the last payment
        # but one is the total paid.
        if i == len(output) - 2 and used != paid:
            return "an extra payment got lost"
    return None


def _interest_bounds(data, output):
    # Kind 1, "Interest days": loose bounds. A month counts as 30 days, so a period is within 5 days of 30 * every.
    for i, row in enumerate(output[1:], 1):
        high = output[i - 1]["balance"] * data["rate"] * (30 * data["every"] + 5)
        low = (row["balance"] + row["principal"]) * data["rate"] * (30 * data["every"] - 5)
        if not low - YEAR <= row["interest"] * YEAR <= high + YEAR:
            return f"payment {i}: the interest is far from that of {data['every']} months"
    # Kind 1, "Amount": without interest rate there is no interest.
    if data["rate"] == 0 and any(row["interest"] for row in output):
        return "interest at a rate of 0"
    return None


# --- changed inputs ---

def changes(data, rng):
    if data["extras"]:
        makers, wanted = [_same, _start_earlier, _holiday, _tail, _tail], 1
    else:
        makers, wanted = [_start_earlier, _holiday, _tail, _every, _every, _day_before, _day_before], 2
    rng.shuffle(makers)
    made = [_scale(data, rng), _extra(data, rng)]
    for maker in dict.fromkeys(makers):
        if wanted and (change := maker(data, rng)):
            made.append(change)
            wanted -= 1
    return [change for change in made if change]


def _neutral(data, rng):
    """In place: a new order, one extra payment in two parts, a holiday in a weekend, an extra payment after the end."""
    if data["extras"] and len(data["extras"]) < 20:
        extra = rng.choice(data["extras"])
        if extra["amount"] > 1:
            part = rng.randint(1, extra["amount"] - 1)
            extra["amount"] -= part
            data["extras"].append({"date": extra["date"], "amount": part})
    last = _due(data, data["count"] - 1)
    after = last.replace(day=_last(last)) + rng.randint(1, 20) * DAY
    if after.year <= 2099 and len(data["extras"]) < 20:
        data["extras"].append({"date": after.isoformat(), "amount": rng.randint(1, data["principal"])})
    day = _due(data, rng.randrange(data["count"]))
    day += (5 - day.weekday()) * DAY
    if 2000 <= day.year <= 2099 and len(data["holidays"]) < 10 and day.isoformat() not in data["holidays"]:
        data["holidays"].append(day.isoformat())
    rng.shuffle(data["holidays"])
    rng.shuffle(data["extras"])


def _same(data, rng):
    changed = deepcopy(data)
    _neutral(changed, rng)
    return "same", changed


def _whole(data):
    """Whether every interest of this input is a whole number of cents, however many days there are."""
    unit = gcd(data["principal"], data["principal"] // data["count"], *(extra["amount"] for extra in data["extras"]))
    return data["rate"] * unit % YEAR == 0


def _scale(data, rng):
    if data["rate"] == 0 or _whole(data):
        return None
    principal, count, rate = data["principal"], data["count"], data["rate"]
    amounts = [extra["amount"] for extra in data["extras"]]
    unit, largest, rest = gcd(principal, principal // count, *amounts), max([principal, *amounts]), principal % count
    options = []
    for by_rate in range(1, 3000 // rate + 1):
        by_money = YEAR // gcd(YEAR, rate * by_rate * unit)
        if by_money * largest <= 10**9 and rest * by_money < count:
            options.append((by_rate, by_money))
    if options:
        by_rate, by_money = rng.choice(options)
    else:
        by_rate, by_money = 3000 // rate, 1 if rest else rng.randint(1, min(1000, 10**9 // largest))
        if by_rate * by_money < 2 or rng.random() < 0.5:
            return None
    changed = deepcopy(data)
    changed["rate"] *= by_rate
    changed["principal"] *= by_money
    for extra in changed["extras"]:
        extra["amount"] *= by_money
    return "scale", changed


def _extra(data, rng):
    if len(data["extras"]) >= 20:
        return None
    days = [_due(data, n) for n in range(min(data["count"], 12))]
    working = [day for day in days if _open(day, data)]
    day = rng.choice(working or days)
    if rng.random() < 0.4:
        day = rng.choice(days) + rng.choice([-9, -1, 0, 1, 2, 3]) * DAY
    if day.isoformat() <= data["start"] or day.year > 2099:
        return None
    changed = deepcopy(data)
    amount = rng.randint(max(1, data["principal"] // 50), data["principal"] // rng.choice([1, 3, 6, 6]))
    changed["extras"].append({"date": day.isoformat(), "amount": amount})
    return "extra", changed


def _start_earlier(data, rng):
    start = date.fromisoformat(data["start"])
    before = start.replace(day=1) - DAY  # the last day of the month before
    if start.day != _last(start):
        if start.day >= before.day and start.day != 30 or start.day > before.day:
            return None
        before = before.replace(day=start.day)
    if before.year < 2000:
        return None
    changed = deepcopy(data)
    changed["start"] = before.isoformat()
    _neutral(changed, rng)
    return "start a month earlier", changed


def _holiday(data, rng):
    days = [day for n in range(min(data["count"], 12)) if _open(day := _due(data, n), data)]
    if not days or len(data["holidays"]) >= 10:
        return None
    changed = deepcopy(data)
    changed["holidays"].insert(0, rng.choice(days).isoformat())
    return "holiday", changed


def _tail(data, rng):
    principal, count = data["principal"], data["count"]
    regular, first = principal // count, date.fromisoformat(data["first_due"])
    earliest = min((extra["date"] for extra in data["extras"]), default="9999")
    options = []
    for n in range(1, count):
        before = _due(data, n - 1)
        if (principal % count < count - n and principal - n * regular >= 10000 and _due(data, n).day == first.day
                and earliest > before.replace(day=_last(before)).isoformat()):
            options.append(n)
    short = [n for n in options if _due(data, n - 1).day != first.day or first.day == 30]
    if not options:
        return None
    n = rng.choice(short or options)
    changed = deepcopy(data)
    changed.update(principal=principal - n * regular, count=count - n, start=_due(data, n - 1).isoformat(),
                   first_due=_due(data, n).isoformat())
    return "without the first payments", changed


def _every(data, rng):
    old, options = data["every"], []
    for new in range(1, 13):
        changed = {**deepcopy(data), "every": new}
        if new != old and (new % old == 0 or old % new == 0) and _fits(changed):
            options.append(changed)
    if data["extras"] or data["count"] < 2 or not options:
        return None
    changed = rng.choice(options)
    _neutral(changed, rng)
    return "every", changed


def _day_before(data, rng):
    first = date.fromisoformat(data["first_due"])
    if data["extras"] or first.day == 1 or (first - DAY).isoformat() <= data["start"]:
        return None
    changed = deepcopy(data)
    changed["first_due"] = (first - DAY).isoformat()
    return "first_due a day earlier", changed


# --- two outputs ---

def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


def _compare_same(data, old, changed, new):
    # Kind 3, "Input" and "Order of events": the order of the lists means nothing, extra payments of one date add up, a
    # weekend is closed already, and an extra payment after the last payment date is ignored.
    return None if old == new else "a change without effect changed the answer"


def _compare_scale(data, old, changed, new):
    by_money, by_rate = changed["principal"] // data["principal"], changed["rate"] // data["rate"]
    by = by_money * by_rate
    if len(old) != len(new):
        return "scaling changed the number of payments"
    for i, (a, b) in enumerate(zip(old, new)):
        # Kind 3, "Principal" and "Order of events": the balances scale with the money, and the rate has no effect on them.
        if a["date"] != b["date"] or any(a[key] * by_money != b[key] for key in AMOUNTS):
            return f"payment {i}: the dates or amounts don't scale"
        # Kind 3, "Amount": the exact interest scales with the balance and with the rate, and each is rounded once.
        off = b["interest"] - by * a["interest"]
        if 2 * abs(off) > by + 1:
            return f"payment {i}: the interest doesn't scale"
        # Kind 3, "Amount": if the scaled interest is whole and so not rounded, the other one is that divided by the scale,
        # rounded to the nearest cent, a half to the even cent.
        if _whole(changed) and (2 * abs(off) > by or 2 * abs(off) == by and a["interest"] % 2):
            return f"payment {i}: the interest is not rounded as the scaled one says"
    return None


def _compare_extra(data, old, changed, new):
    day, amount = changed["extras"][-1]["date"], changed["extras"][-1]["amount"]
    if len(new) > len(old) or any(a["date"] != b["date"] for a, b in zip(old, new)):
        return "an extra payment changed a date or made the loan longer"
    at = next((i for i, row in enumerate(old) if row["date"] >= day), len(old))
    # Kind 3, "Order of events": an extra payment has no effect on the payments before it, or after the last payment.
    if old[:at] != new[:at] or at == len(old) and old != new:
        return "an extra payment changed an earlier payment"
    if at == len(old):
        return None
    # Kind 3, "Order of events": it is used at the first payment date from its own date on, as far as it is still owed.
    if len(new) <= at or new[at]["extra"] != min(old[at]["extra"] + amount, _owed(data, old, at)):
        return "the new extra payment is not used where it should be"
    # Kind 3, "Order of events": on the payment date itself it comes after the interest, so that stays the same.
    if day == old[at]["date"] and new[at]["interest"] != old[at]["interest"]:
        return "an extra payment on the payment date changed the interest of that payment"
    for i in range(at, len(new)):
        a, b = old[i], new[i]
        # Kind 3, "Principal" and "Order of events": while something is owed, the balance is lower by the new amount and
        # nothing else about the amounts changes.
        if b["balance"] and (b["principal"] != a["principal"] or b["balance"] != a["balance"] - amount
                             or i > at and b["extra"] != a["extra"]):
            return f"payment {i}: the new extra payment has another effect than its amount"
        if b["interest"] > a["interest"]:
            return f"payment {i}: an extra payment raised the interest"
        # Kind 3, "Amount": for the same period the interest is proportional to the balance, up to the rounding.
        before = old[i - 1]["date"] if i else ""
        if any(before < extra["date"] < a["date"] for extra in data["extras"]) or i == at and day == a["date"]:
            continue
        owed = _owed(data, old, i)
        less = max(0, owed - amount) if i == at else new[i - 1]["balance"]
        if 2 * abs(a["interest"] * less - b["interest"] * owed) > owed + less:
            return f"payment {i}: the interest is not in proportion to the balance"
    return None


def _compare_start(data, old, changed, new):
    # Kind 3, "Interest days": only the first period changes.
    if len(old) != len(new) or old[1:] != new[1:] or any(old[0][key] != new[0][key] for key in ("date", *AMOUNTS)):
        return "an earlier start changed more than the first interest"
    # Kind 3, "Interest days": every month counts as 30 days and a last day of the month as day 30, so the first period
    # gets 30 days longer. The balance it is worked out on lies between the two used here.
    more = (new[0]["interest"] - old[0]["interest"]) * YEAR
    low, high = old[0]["balance"] + old[0]["principal"], data["principal"]
    if not low * data["rate"] * 30 - YEAR <= more <= high * data["rate"] * 30 + YEAR:
        return "a start one month earlier doesn't add the interest of 30 days"
    return None


def _compare_holiday(data, old, changed, new):
    holiday = changed["holidays"][0]
    for i, (a, b) in enumerate(zip(old, new)):
        # Kind 3, "Payment dates": a new holiday has an effect only on a payment taken on that day.
        if (a["date"] == b["date"]) == (a["date"] == holiday):
            return f"payment {i}: a new holiday has the wrong effect on the date"
        # Kind 3, "Payment dates": that payment moves to a later day, and to an earlier one only if the month has no working
        # day left.
        if b["date"] < a["date"]:
            day = date.fromisoformat(holiday)
            if any(_open(day.replace(day=d), changed) for d in range(day.day + 1, _last(day) + 1)):
                return f"payment {i}: it moved back though a later working day is left"
    # Kind 3, "Interest days": periods run between due dates, so without extra payments no amount changes.
    if not data["extras"] and [{**row, "date": ""} for row in old] != [{**row, "date": ""} for row in new]:
        return "a new holiday changed an amount"
    return None


def _compare_tail(data, old, changed, new):
    # Kind 3, "Due dates", "Interest days" and "Order of events": a loan of what is owed after some payments, that starts on
    # the due date of the last of them, has the other payments of the old loan.
    return None if old[data["count"] - changed["count"]:] == new else "the rest of the loan is not the same as a loan"


def _february(data, i):
    """Whether the period of payment i starts or ends in February on a day that depends on the length of the month."""
    return date.fromisoformat(data["first_due"]).day > 27 and 2 in (_due(data, i - 1).month, _due(data, i).month)


def _compare_every(data, old, changed, new):
    # Kind 3, "Due dates" and "Principal": the first payment and all amounts but the interest stay the same.
    if len(old) != len(new) or old[0] != new[0] or any(a[key] != b[key] for a, b in zip(old, new) for key in AMOUNTS):
        return "another `every` changed the first payment or the principal"
    p, q = data["every"], changed["every"]
    for i in range(1, len(old)):
        # Kind 3, "Due dates": payments that are the same number of months after first_due have the same date.
        if i * p % q == 0 and i * p // q < len(new) and old[i]["date"] != new[i * p // q]["date"]:
            return f"payment {i}: another date than the payment as many months after first_due"
        # Kind 3, "Interest days": every month counts as 30 days, so the interest is in proportion to `every`.
        if not _february(data, i) and not _february(changed, i):
            if 2 * abs(old[i]["interest"] * q - new[i]["interest"] * p) > p + q:
                return f"payment {i}: the interest is not in proportion to the months"
    return None


def _compare_day_before(data, old, changed, new):
    # Kind 3, "Principal": without extra payments the dates have no effect on the principal parts and balances.
    if len(old) != len(new) or any(a[key] != b[key] for a, b in zip(old, new) for key in AMOUNTS):
        return "another first_due changed the principal"
    # Kind 3, "Interest days": the first period gets one day shorter. If it ended on a 31st, that may also be none.
    less, a_day = (old[0]["interest"] - new[0]["interest"]) * YEAR, data["principal"] * data["rate"]
    if not (0 if data["first_due"].endswith("31") else a_day - YEAR) <= less <= a_day + YEAR:
        return "one day less has the wrong effect on the first interest"
    # Kind 3, "Interest days": both ends of a later period move by the same day, and a 31st counts as a 30th.
    for i in range(1, len(old)):
        if not _february(data, i) and old[i]["interest"] != new[i]["interest"]:
            return f"payment {i}: the interest changed though the period is as long as before"
    return None


COMPARE = {"same": _compare_same, "scale": _compare_scale, "extra": _compare_extra,
           "start a month earlier": _compare_start, "holiday": _compare_holiday,
           "without the first payments": _compare_tail, "every": _compare_every,
           "first_due a day earlier": _compare_day_before}
