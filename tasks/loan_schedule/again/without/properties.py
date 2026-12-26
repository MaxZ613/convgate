"""Properties of a right answer for loan_schedule. Each comment gives the kind (1, 2 or 3) and the rule of spec.md."""
from calendar import monthrange
from datetime import date, timedelta
from math import gcd

TOP = 10**9
UNIT = 10000 * 360  # interest * UNIT = balance * rate * days
KEYS = {"date", "extra", "interest", "principal", "balance"}


# ---------------------------------------------------------------- one output

def check(data, output):
    for rule in (_shape, _dates, _date_bounds, _balances, _principal_parts, _extra_totals, _interest_bounds):
        if reason := rule(data, output):
            return reason
    return None


def _shape(data, output):
    # Kind 1, "Output": a list of 1 to `count` objects with these keys; amounts are integers and never negative.
    if type(output) is not list or not 1 <= len(output) <= data["count"]:
        return "not a list of 1 to count payments"
    for row in output:
        if type(row) is not dict or set(row) != KEYS:
            return "a payment has the wrong keys"
        if any(type(row[key]) is not int or row[key] < 0 for key in KEYS - {"date"}):
            return "an amount is not an integer from 0"
        if type(row["date"]) is not str or _day(row["date"]).isoformat() != row["date"]:
            return "a date is not written YYYY-MM-DD"
    return None


def _dates(data, output):
    # Kind 1, "Payment dates": a payment date is a working day, in the calendar month of its due date.
    for n, row in enumerate(output):
        day = _day(row["date"])
        if not _is_open(day, data["holidays"]):
            return f"{day} is not a working day"
        if _month(day) != _month(_day(data["first_due"])) + n * data["every"]:
            return f"payment {n + 1} is not in the month in which it is due"
    return None


def _date_bounds(data, output):
    closed = len(data["holidays"])
    longest = closed + 2 * (closed // 5 + 1)
    for n, row in enumerate(output):
        day, due = _day(row["date"]), _due(data, n)
        # Kind 1 (bound), "Payment dates": no further from the due date than the longest possible row of closed days.
        if abs((day - due).days) > longest:
            return f"{day} is too far from the day of the month of first_due"
        # Kind 1 (lower bound), "Payment dates": before the due date only if the month has no working day left.
        if day < due and _open_left(due, data["holidays"]):
            return f"{day} is before the due date, though a working day follows in that month"
    return None


def _balances(data, output):
    # Kind 2, "Order of events": what is lent equals what was repaid so far plus what is still owed.
    owed = data["principal"]
    for row in output:
        owed -= row["extra"] + row["principal"]
        if owed != row["balance"]:
            return f"{row['date']}: repayments and balance do not add up to the balance before"
    # Kind 1, "Order of events": the schedule ends with the first payment after which the balance is 0.
    if output[-1]["balance"] != 0 or any(row["balance"] == 0 for row in output[:-1]):
        return "the schedule does not end with the first balance of 0"
    return None


def _principal_parts(data, output):
    # Kind 1, "Principal": the regular part is the same for the whole loan, and only the last payment may differ.
    if len({row["principal"] for row in output[:-1]}) > 1:
        return "the regular principal part changes"
    if len(output) > 1 and output[0]["principal"] == 0:
        return "a payment that is not the last repays nothing"
    if 1 < len(output) < data["count"] and output[-1]["principal"] > output[0]["principal"]:
        return "a payment before number count repays more than the regular part"
    # Kind 1 (bound), "Principal": rounded down, so `count` regular parts are not more than the loan.
    if any(row["principal"] * data["count"] > data["principal"] for row in output[:data["count"] - 1]):
        return "the regular principal part is too large"
    return None


def _extra_totals(data, output):
    # Kind 1 (bound), "Order of events": no more is used than what was paid up to that payment date.
    used = 0
    for row in output:
        used += row["extra"]
        if used > _extras_in(data, "", row["date"]):
            return f"{row['date']}: more extra payments used than were made by then"
    # Kind 2, "Order of events": if something was still owed at the last payment, all extra payments up to it were used.
    if output[-1]["principal"] > 0 and used != _extras_in(data, "", output[-1]["date"]):
        return "the extra payments used do not add up to those made"
    return None


def _interest_bounds(data, output):
    # Kind 1 (bounds, with a cent to spare), "Interest days" and "Amount": a month counts as 30 days, and the ends of a
    # period move that by at most 2 days down between due dates, by less than a month in the first period. The balance is
    # at least what is owed after the extra payments of the payment date, and at most that plus those extra payments.
    start, first = _day(data["start"]), _day(data["first_due"])
    months = _month(first) - _month(start)
    for n, row in enumerate(output):
        low, high = (30 * data["every"] - 2, 30 * data["every"]) if n else (max(0, 30 * months - 29), 30 * months + 30)
        least = row["balance"] + row["principal"]
        most = least + min(row["extra"], _extras_in(data, row["date"], row["date"]))
        if row["interest"] * UNIT < least * data["rate"] * low - UNIT:
            return f"{row['date']}: too little interest for the balance and the period"
        if row["interest"] * UNIT > most * data["rate"] * high + UNIT:
            return f"{row['date']}: too much interest for the balance and the period"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    made = {name: make(data, rng) for name, make in MAKERS.items()}
    names = [name for name in made if made[name] and name != "extra"]
    chosen = rng.sample(names, min(len(names), 2))
    if made["extra"]:
        chosen.insert(rng.randint(0, len(chosen)), "extra")
    return [(name, made[name]) for name in chosen]


def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


def _without_effect(data, rng):
    """`data` with edits that have no effect by the spec."""
    holidays, extras = list(data["holidays"]), [dict(extra) for extra in data["extras"]]
    # Kind 3, "Input": several extra payments may have the same date, so one can be split in two.
    large = [n for n, extra in enumerate(extras) if extra["amount"] > 1]
    if large and len(extras) < 20:
        extra = extras[rng.choice(large)]
        part = rng.randint(1, extra["amount"] - 1)
        extra["amount"] -= part
        extras.append({"date": extra["date"], "amount": part})
    # Kind 3, "Order of events": extra payments dated after the last payment date are ignored.
    after = _month(_day(data["first_due"])) + (data["count"] - 1) * data["every"] + 1
    if after < 2100 * 12 and len(extras) < 20:
        extras.append({"date": date(after // 12, after % 12 + 1, rng.randint(1, 28)).isoformat(),
                       "amount": rng.randint(1, data["principal"])})
    # Kind 3, "Payment dates": Saturdays and Sundays are no working days anyway, so a holiday there changes nothing.
    due = _due(data, rng.randrange(min(data["count"], 6)))
    weekend = due + timedelta(days=5 + rng.randint(0, 1) - due.weekday())
    if len(holidays) < 10 and weekend.year < 2100 and weekend.isoformat() not in holidays:
        holidays.append(weekend.isoformat())
    # Kind 3, "Input": holidays and extras are in no particular order.
    rng.shuffle(holidays)
    rng.shuffle(extras)
    return {**data, "holidays": holidays, "extras": extras}


def _make_scale(data, rng):
    largest = max([data["principal"], *(extra["amount"] for extra in data["extras"])])
    money = [k for k in (1, 7, 10, 60, 120, 360, 720, 1000, 3600) if k * largest <= TOP]
    if data["principal"] % data["count"]:
        money = [1]
    rates = [k for k in (1, 2, 3, 5, 6, 10, 12, 30, 100) if 0 < k * data["rate"] <= 3000]
    pairs = sorted((a * b, a, b) for a in money for b in rates if a * b > 1)
    if not pairs:
        return None
    _, by, rate_by = rng.choice(pairs[-6:])
    extras = [{**extra, "amount": extra["amount"] * by} for extra in data["extras"]]
    return _without_effect({**data, "principal": data["principal"] * by, "rate": data["rate"] * rate_by,
                            "extras": extras}, rng)


def _compare_scale(data, output, changed, changed_output):
    # Kind 3, "Principal" and "Amount": if `principal` (a multiple of `count`) and all extra payments are multiplied by one
    # number and `rate` by another, the money is multiplied by the first and the exact interest by both. Each interest is
    # rounded once to the nearest cent, an exact half to the even cent.
    if len(output) != len(changed_output):
        return "scaling the amounts changes the number of payments"
    by = changed["principal"] // data["principal"]
    both = by * (changed["rate"] // data["rate"])
    unit = gcd(data["principal"], data["principal"] // data["count"], *(extra["amount"] for extra in data["extras"]))
    whole = unit * data["rate"] * both % UNIT == 0  # then the larger interest needs no rounding
    for old, new in zip(output, changed_output):
        if old["date"] != new["date"]:
            return "scaling the amounts changes a date"
        if any(new[key] != by * old[key] for key in ("extra", "principal", "balance")):
            return f"{old['date']}: the amounts do not scale"
        off = 2 * abs(new["interest"] - both * old["interest"])
        if off > both + (0 if whole else 1):
            return f"{old['date']}: the interest is not the nearest cent, judged by the scaled loan"
        if whole and off == both and old["interest"] % 2:
            return f"{old['date']}: an exact half cent was not rounded to the even cent, judged by the scaled loan"
    return None


def _make_start(data, rng):
    start, first = _day(data["start"]), _day(data["first_due"])
    limit = min([first, *(_day(extra["date"]) for extra in data["extras"])])
    before = start.replace(day=1) - timedelta(days=1)
    options = [before, start - timedelta(days=1), before.replace(day=min(start.day, before.day))]
    if start.day >= 30 and _length(start) == 31:
        options += 3 * [start.replace(day=61 - start.day)]
    options = [day for day in options if day.year >= 2000 and day < limit]
    if not options:
        return None
    return _without_effect({**data, "start": rng.choice(options).isoformat()}, rng)


def _compare_start(data, output, changed, changed_output):
    # Kind 3, "Interest days": `start` only matters for the first period. Moving it adds 30 days for each month and one for
    # each day of the month, where the last day of a month counts as day 30; so the 30th and the 31st are the same. A first_due
    # on the 31st counts one day less after a start that counts as 30.
    if output[1:] != changed_output[1:]:
        return "another start changes a later payment"
    old, new = output[0], changed_output[0]
    if any(old[key] != new[key] for key in KEYS - {"interest"}):
        return "another start changes more than the interest of the first payment"
    one, two = _day(data["start"]), _day(changed["start"])
    more = 30 * (_month(one) - _month(two)) + _day_30(one) - _day_30(two)
    if _day(data["first_due"]).day == 31:
        more += _counts_as_30(one) - _counts_as_30(two)
    return _more_days(data, old, new, more)


def _more_days(data, old, new, days):
    """Kind 3, "Amount": what `days` more days on the same balance add to the interest, give or take the rounding."""
    if days == 0:
        return None if old["interest"] == new["interest"] else "the interest changes, though the days stay the same"
    if _extras_in(data, old["date"], old["date"]):
        return None
    added = (old["balance"] + old["principal"]) * data["rate"] * days
    if abs((new["interest"] - old["interest"]) * UNIT - added) > UNIT:
        return f"the first interest does not change by {days} days of interest"
    return None


def _make_due(data, rng):
    first = _day(data["first_due"])
    if first.day >= 30 and _length(first) == 31:
        options = [61 - first.day]
    else:
        options = [first.day - 1, first.day + 1]
    options = [first.replace(day=day) for day in options if 1 <= day <= _length(first)]
    options = [day for day in options if day > _day(data["start"])]
    return {**data, "first_due": rng.choice(options).isoformat()} if options else None


def _compare_due(data, output, changed, changed_output):
    # Kind 3, "Payment dates": a due date in the same place keeps its payment date. One day later never means an earlier
    # payment, and the same payment date if the earlier day is not a working day.
    for n, (old, new) in enumerate(zip(output, changed_output)):
        (low, first), (high, second) = sorted(((_due(data, n), old["date"]), (_due(changed, n), new["date"])))
        if first > second:
            return f"payment {n + 1} is due later, but paid earlier"
        if first != second and (low == high or not _is_open(low, data["holidays"])):
            return f"payment {n + 1} has another date, though no working day lies between the due dates"
    # Kind 3, "Order of events": moving the due dates inside their months changes no repayment as long as no extra payment
    # lies between the old and the new payment date.
    # Kind 3, "Interest days": the first period gets one day more for each day that first_due moves, except that the 31st
    # counts as the 30th after a start that counts as 30. Between later due dates the 30th and the 31st count the same.
    one, two = _day(data["first_due"]), _day(changed["first_due"])
    same_days = {one.day, two.day} == {30, 31}
    if reason := _same_repayments(data, output, changed_output, interest_from=1 if same_days else None):
        return reason
    old, new = output[0], changed_output[0]
    if _extras_in(data, *sorted((old["date"], new["date"]))):
        return None
    more = two.day - one.day
    if same_days and _counts_as_30(_day(data["start"])):
        more = 0
    return _more_days(data, old, new, more)


def _same_repayments(data, output, changed_output, interest_from):
    """The first difference in money, up to the first payment that has an extra payment around its two dates."""
    for n, (old, new) in enumerate(zip(output, changed_output)):
        if _extras_in(data, *sorted((old["date"], new["date"]))) and old["date"] != new["date"]:
            return None
        if any(old[key] != new[key] for key in ("extra", "principal", "balance")):
            return f"payment {n + 1}: other repayments, though only dates moved"
        if interest_from is not None and n >= interest_from and old["interest"] != new["interest"]:
            return f"payment {n + 1}: other interest, though the interest days stay the same"
    return None if len(output) == len(changed_output) else "another number of payments, though only dates moved"


def _make_holiday(data, rng):
    if len(data["holidays"]) >= 10:
        return None
    dues = [_due(data, n) for n in range(min(data["count"], 8))]
    options = [day for day in dues if _is_open(day, data["holidays"])]
    if not options:
        return None
    late = [day for day in options if day.day >= 28]
    day = rng.choice(late if late and rng.random() < 0.5 else options)
    return {**data, "holidays": [*data["holidays"], day.isoformat()]}


def _compare_holiday(data, output, changed, changed_output):
    # Kind 3, "Payment dates": when a due date becomes a holiday, its payment moves to the next working day, or to the last
    # one before if the month has none left. No other payment date changes.
    added = _day(changed["holidays"][-1])
    for old, new in zip(output, changed_output):
        one, two = _day(old["date"]), _day(new["date"])
        if _month(one) != _month(added):
            if one != two:
                return "a new holiday moves a payment of another month"
            continue
        if one == two:
            return "the due date became a holiday, but the payment stays where it was"
        low, high = sorted((one, two))
        if any(_is_open(low + timedelta(days=k), changed["holidays"]) for k in range(1, (high - low).days)):
            return "a new holiday moves the payment past a working day"
        if two < one and _open_left(one, changed["holidays"]):
            return "a new holiday moves the payment back, though a working day follows in that month"
    # Kind 3, "Interest days": the periods run between due dates, so a moved payment date changes no interest, and no
    # repayment unless an extra payment lies between the two dates.
    return _same_repayments(data, output, changed_output, interest_from=0)


def _make_every(data, rng):
    every, span = data["every"], (data["count"] - 1) * data["every"]
    options = [k for k in range(1, 13) if k != every and (k % every == 0 or every % k == 0) and k <= span]
    if not options:
        return None
    new = rng.choice(options[:3])
    return {**data, "every": new, "count": min(60, span // new + 1)}


def _compare_every(data, output, changed, changed_output):
    # Kind 3, "Due dates": each due date is counted from first_due, so with another `every` the payments that fall in the
    # same month keep their dates.
    dates = {_month(_day(row["date"])): row["date"] for row in output}
    for row in changed_output:
        if dates.get(_month(_day(row["date"])), row["date"]) != row["date"]:
            return "with another number of months between payments, a payment of the same month has another date"
    # Kind 3, "Order of events": the first payment comes before `every` matters.
    if any(output[0][key] != changed_output[0][key] for key in ("date", "extra", "interest")):
        return "another number of months between payments changes the first date, extra or interest"
    return None


def _make_extra(data, rng):
    if len(data["extras"]) >= 20:
        return None
    dues = [_due(data, n) for n in range(min(data["count"], 8))]
    closed = [day for day in dues if not _is_open(day, data["holidays"])]
    if closed and rng.random() < 0.35:
        day = rng.choice(closed) + timedelta(days=rng.choice([0, 0, 1, 2]))
    else:
        day = rng.choice([day for day in dues if day not in closed] or dues)
        day += timedelta(days=rng.choice([0, 0, 0, 0, -1, 1]))
    if rng.random() < 0.1:
        day = _day(data["start"]) + timedelta(days=1)
    if day <= _day(data["start"]) or day.year > 2099:
        day = _day(data["first_due"])
    part = data["principal"] // data["count"]
    unit = gcd(data["principal"], part, *(extra["amount"] for extra in data["extras"]))
    amount = rng.choice([unit * rng.randint(1, max(1, part // unit)), part, 2 * part, data["principal"]])
    extras = [*data["extras"], {"date": day.isoformat(), "amount": min(amount, TOP)}]
    return {**data, "extras": extras}


def _compare_extra(data, output, changed, changed_output):
    # Kind 3, "Order of events": one more extra payment is used by the first payment on or after its date, as far as something
    # is still owed there. Payments before it stay the same. Later ones keep their dates and may only become fewer.
    day, amount = changed["extras"][-1]["date"], changed["extras"][-1]["amount"]
    at = sum(row["date"] < day for row in output)
    if output[:at] != changed_output[:at]:
        return "an extra payment changes a payment before it"
    if at == len(output):
        return None if len(changed_output) == at else "an extra payment after the last payment is not ignored"
    if not at < len(changed_output) <= len(output):
        return "an extra payment leaves out the payment that uses it, or adds payments"
    if any(old["date"] != new["date"] for old, new in zip(output, changed_output)):
        return "an extra payment changes a payment date"
    old, new = output[at], changed_output[at]
    if new["extra"] - old["extra"] != min(amount, old["balance"] + old["principal"]):
        return f"{old['date']}: the added extra payment is not used here as far as something is owed"
    # Kind 3, "Order of events": an extra payment on the payment date comes after the interest is worked out.
    if day == old["date"] and new["interest"] != old["interest"]:
        return f"{day}: an extra payment on the payment date changes the interest of that payment"
    # Kind 3, "Amount": an earlier one lowers the interest in proportion to the balance, give or take the rounding.
    if day < old["date"] and not _extras_in(data, old["date"], old["date"]):
        one, two = old["balance"] + old["principal"], new["balance"] + new["principal"]
        if 2 * abs(old["interest"] * two - new["interest"] * one) > one + two:
            return f"{old['date']}: the interest does not follow the balance left by the added extra payment"
    # Kind 3, "Principal": the regular part does not depend on extra payments.
    if any(a["principal"] != b["principal"] for a, b in zip(output, changed_output[:-1])):
        return "an extra payment changes the regular principal part"
    # Kind 3, "Order of events": with less owed, later payments have no more interest and use no more extra payments.
    for a, b in zip(output[at + 1:], changed_output[at + 1:]):
        if b["interest"] > a["interest"] or b["extra"] > a["extra"]:
            return f"{a['date']}: an earlier extra payment raises the interest or the extra payments used"
    return None


MAKERS = {"extra": _make_extra, "scale": _make_scale, "start": _make_start, "due": _make_due,
          "holiday": _make_holiday, "every": _make_every}
COMPARE = {"extra": _compare_extra, "scale": _compare_scale, "start": _compare_start, "due": _compare_due,
           "holiday": _compare_holiday, "every": _compare_every}


# ---------------------------------------------------------------- helpers

def _day(text):
    return date.fromisoformat(text)


def _month(day):
    return day.year * 12 + day.month - 1


def _length(day):
    return monthrange(day.year, day.month)[1]


def _due(data, n):
    first = _day(data["first_due"])
    year, month = divmod(_month(first) + n * data["every"], 12)
    return date(year, month + 1, min(first.day, monthrange(year, month + 1)[1]))


def _is_open(day, holidays):
    return day.weekday() < 5 and day.isoformat() not in holidays


def _open_left(day, holidays):
    """Whether the month of `day` has a working day from `day` on."""
    return any(_is_open(day.replace(day=d), holidays) for d in range(day.day, _length(day) + 1))


def _counts_as_30(day):
    return day.day in (30, _length(day))


def _day_30(day):
    return 30 if _counts_as_30(day) else day.day


def _extras_in(data, low, high):
    """The total of the extra payments dated from `low` to `high`."""
    return sum(extra["amount"] for extra in data["extras"] if low <= extra["date"] <= high)
