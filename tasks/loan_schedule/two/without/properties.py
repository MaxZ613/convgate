"""Properties of a right loan schedule. The kind (1, 2 or 3) and the rule of the spec stand at each."""
from calendar import monthrange
from collections import Counter
from datetime import date, timedelta
from fractions import Fraction

DAY = timedelta(days=1)
KEYS = {"date", "extra", "interest", "principal", "balance"}
FULL = 3600000  # rate / 10000 * days / 360


def _day(text):
    return date.fromisoformat(text)


def _length(day):
    return monthrange(day.year, day.month)[1]


def _months_later(day, months, wanted):
    index = day.year * 12 + day.month - 1 + months
    year, month = index // 12, index % 12 + 1
    return date(year, month, min(wanted, monthrange(year, month)[1]))


def _due(data, n):
    """Due date of payment n, from 0. Only for choosing changes."""
    first = _day(data["first_due"])
    return _months_later(first, n * data["every"], first.day)


def _is_open(day, holidays):
    return day.weekday() < 5 and day.isoformat() not in holidays


# ---------------------------------------------------------------------------------------------------------------- check

def check(data, output):
    # Kind 1. "Output": a list with one object per payment, `count` at most; five keys; whole amounts, never below 0.
    if type(output) is not list or not 1 <= len(output) <= data["count"]:
        return "not a list of 1 to `count` payments"
    for i, row in enumerate(output):
        if type(row) is not dict or set(row) != KEYS:
            return f"payment {i}: not an object with the five keys"
        for key in KEYS - {"date"}:
            if type(row[key]) is not int or row[key] < 0:
                return f"payment {i}: {key} is not an integer from 0"
        try:
            if type(row["date"]) is not str or _day(row["date"]).isoformat() != row["date"]:
                return f"payment {i}: date is not written YYYY-MM-DD"
        except ValueError:
            return f"payment {i}: not a date"

    first = _day(data["first_due"])
    for i, row in enumerate(output):
        day = _day(row["date"])
        # Kind 1. "Payment dates": a payment is taken on a working day.
        if not _is_open(day, data["holidays"]):
            return f"payment {i}: {day} is not a working day"
        # Kind 1. "Payment dates": the payment date stays in the calendar month of the due date.
        if (day.year - first.year) * 12 + day.month - first.month != i * data["every"]:
            return f"payment {i}: {day} is not in the month the payment is due"

    # Kind 2. "Order of events": what is owed goes down by the extra payments used and the principal part, nothing else.
    owed = data["principal"]
    for i, row in enumerate(output):
        if owed - row["extra"] - row["principal"] != row["balance"]:
            return f"payment {i}: the balance does not go down by extra and principal"
        owed = row["balance"]
    # Kind 1. "Order of events": the schedule ends with the first payment after which the balance is 0.
    if output[-1]["balance"] != 0 or any(row["balance"] == 0 for row in output[:-1]):
        return "the balance is not 0 after the last payment only"

    # Kind 1. "Principal": the regular part is principal / count rounded down; only payment `count` may repay more.
    for i, row in enumerate(output[:data["count"] - 1]):
        if row["principal"] * data["count"] > data["principal"]:
            return f"payment {i}: more principal than an equal share"
    # Kind 1. "Principal": the regular part is the same for the whole loan; only the payment that ends it may differ.
    if len({row["principal"] for row in output[:-1]}) > 1:
        return "the principal part changes during the loan"
    if 1 < len(output) < data["count"] and output[-1]["principal"] > output[0]["principal"]:
        return "the last principal part is above the regular one"
    # Kind 1. "Principal": only extra payments can end the loan before payment `count`.
    if len(output) < data["count"] and not any(row["extra"] for row in output):
        return "fewer payments than agreed without any extra payment"

    # Kind 1. "Order of events": by a payment date no more extra money is used than was paid up to that date.
    used = 0
    for i, row in enumerate(output):
        used += row["extra"]
        if used > sum(extra["amount"] for extra in data["extras"] if extra["date"] <= row["date"]):
            return f"payment {i}: more extra payments used than made so far"
    return None


# -------------------------------------------------------------------------------------------------------------- changes

def changes(data, rng):
    made = []
    for options in ([_add_extras], [_later_loan, _longer_steps]):
        made += _first_that_fits(options, data, rng)
    zero = _no_days(data)
    order = [_move_start, _move_due, _close_days, _other_rate]
    weights = [6 if zero else 3, 2, 3, 2]
    chosen = []
    while order:
        i = rng.choices(range(len(order)), weights)[0]
        chosen.append(order.pop(i))
        weights.pop(i)
    more = []
    for option in chosen:
        if len(more) < 2:
            more += _first_that_fits([option], data, rng)
    made += more
    rng.shuffle(made)
    return made


def _first_that_fits(options, data, rng):
    for option in options:
        changed = option(data, rng)
        if changed is not None:
            for name in "holidays", "extras":
                changed[name] = list(changed[name])
                rng.shuffle(changed[name])
            return [(option.__name__.strip("_"), changed)]
    return []


def _add_extras(data, rng):
    room = min(4, 20 - len(data["extras"]))
    if room < 1:
        return None
    start, added = _day(data["start"]), []
    share = data["principal"] // data["count"]
    for _ in range(rng.randint(1, room)):
        due = _due(data, rng.randrange(min(data["count"], 12)))
        day = due + timedelta(days=rng.choice([0, 0, 0, 1, 1, 2, 3, -1, -2, -3, rng.randint(-25, 25)]))
        if day > start and day.year < 2100:
            amount = rng.choice([share, rng.randint(1, share), rng.randint(1, share),
                                 rng.randint(1, data["principal"] // 3)])
            if rng.random() < 0.05:
                amount = data["principal"]
            added.append({"date": day.isoformat(), "amount": amount})
    return {**data, "extras": data["extras"] + added} if added else None


def _later_loan(data, rng):
    count, wanted = data["count"], _day(data["first_due"]).day
    share, rest = divmod(data["principal"], count)
    fits = []
    for k in range(1, count):
        before, due = _due(data, k - 1), _due(data, k)
        month_end = before.replace(day=_length(before)).isoformat()
        if any(extra["date"] <= month_end for extra in data["extras"]):
            break
        if due.day == wanted and rest < count - k and data["principal"] - k * share >= 10000:
            fits.append((k, before, due))
    if not fits:
        return None
    k, before, due = rng.choice(fits[:12])
    return {**data, "principal": data["principal"] - k * share, "count": count - k, "start": before.isoformat(),
            "first_due": due.isoformat()}


def _longer_steps(data, rng):
    first = _day(data["first_due"])
    fits = [k for k in range(2, 12 // data["every"] + 1)
            if first.year * 12 + first.month - 1 + (data["count"] - 1) * data["every"] * k < 2100 * 12]
    return {**data, "every": data["every"] * rng.choice(fits)} if fits and data["count"] > 1 else None


def _close_days(data, rng):
    room = min(4, 10 - len(data["holidays"]))
    added = set()
    for _ in range(room):
        due = _due(data, rng.randrange(min(data["count"], 12)))
        day = due + timedelta(days=rng.choice([0, 0, 0, 1, 2, -1, -2, 3]))
        if 2000 <= day.year < 2100 and _is_open(day, data["holidays"]):
            added.add(day.isoformat())
    return {**data, "holidays": data["holidays"] + sorted(added)} if added else None


def _other_rate(data, rng):
    rate = rng.choice([rng.randint(1, 3000), min(3000, data["rate"] * rng.randint(2, 9)), 3000])
    return {**_with_nothing_new(data, rng), "rate": rate} if rate != data["rate"] else None


def _move_start(data, rng):
    old, first = _day(data["start"]), _day(data["first_due"])
    earliest = min([first, *(_day(extra["date"]) for extra in data["extras"])])
    wanted = 31 if old.day == _length(old) else old.day
    options = [_months_later(old, -months, wanted) for months in (1, 1, 2, 3, 5, 7, 12) if old.year > 2001]
    if not _no_days(data):
        options += [old.replace(day=day) for day in (rng.randint(1, 27), 28, _length(old) - 1, _length(old), 30)
                    if day <= _length(old)]
        options += [_months_later(old, -1, day) for day in (rng.randint(1, 27), 30, 31) if old.year > 2001]
    options = [day for day in options if day != old and day < earliest]
    return {**_with_nothing_new(data, rng), "start": rng.choice(options).isoformat()} if options else None


def _move_due(data, rng):
    old, start = _day(data["first_due"]), _day(data["start"])
    options = [_months_later(old, months, day) for months in (0, 0, 1, 2, -1) if 2001 < old.year < 2099
               for day in (31, old.day, rng.randint(1, 28))]
    last = (data["count"] - 1) * data["every"]
    options = [day for day in options if day != old and day > start and day.year * 12 + day.month - 1 + last < 25200]
    if not options:
        return None
    new = rng.choice(options)
    later = max(old, new)
    if any(extra["date"] <= later.replace(day=_length(later)).isoformat() for extra in data["extras"]):
        return None
    return {**data, "first_due": new.isoformat()}


def _with_nothing_new(data, rng):
    """Changes without any effect (kind 3): a holiday on a weekend; a holiday later in the month than a due date that is
    a working day ("Payment dates"); an extra payment made in two parts on its date; one after the month of the last due
    date, so after the last payment date ("Order of events")."""
    holidays, extras = list(data["holidays"]), [dict(extra) for extra in data["extras"]]
    for _ in range(3):
        due = _due(data, rng.randrange(min(data["count"], 12)))
        day = due.replace(day=rng.randint(1, _length(due)))
        if rng.random() < 0.6 and due.day < _length(due):
            day = due.replace(day=rng.choice([due.day + 1, _length(due)]))
        harmless = day.weekday() >= 5 or day > due and _is_open(due, data["holidays"])
        if harmless and len(holidays) < 10 and day.isoformat() not in holidays:
            holidays.append(day.isoformat())
    if extras and len(extras) < 20:
        extra = rng.choice(extras)
        if extra["amount"] > 1:
            part = rng.randint(1, extra["amount"] - 1)
            extra["amount"] -= part
            extras.append({"date": extra["date"], "amount": part})
    last = _due(data, data["count"] - 1)
    after = last.replace(day=_length(last)) + timedelta(days=rng.randint(1, 20))
    if len(extras) < 20 and after.year < 2100 and rng.random() < 0.5:
        extras.append({"date": after.isoformat(), "amount": rng.randint(1, data["principal"])})
    return {**data, "holidays": holidays, "extras": extras}


# -------------------------------------------------------------------------------------------------------------- compare

def compare(name, data, output, changed, changed_output):
    return globals()["_compare_" + name](data, output, changed, changed_output)


def _differ(rows, others, keys=("date", "extra", "interest", "principal", "balance")):
    for i, (one, two) in enumerate(zip(rows, others)):
        for key in keys:
            if one[key] != two[key]:
                return f"payment {i}: {key} goes from {one[key]} to {two[key]}, but the change has no effect on it"
    return None


def _nobody_paid_on(data, day):
    return all(extra["date"] != day for extra in data["extras"])


def _compare_add_extras(data, output, changed, changed_output):
    # Kind 3. "Order of events": an added extra payment is taken off the balance at the first payment dated on or after
    # it, never below 0. It lowers the interest of that payment in proportion if dated before, not if dated on the day.
    # The payment dates and the regular part stay. After the last payment date it is ignored.
    added = Counter()
    for sign, extras in (1, changed["extras"]), (-1, data["extras"]):
        for extra in extras:
            added[extra["date"]] += sign * extra["amount"]
    if len(changed_output) > len(output):
        return "an added extra payment makes the loan longer"
    taken, previous = 0, ""
    for i, (old, new) in enumerate(zip(output, changed_output)):
        if old["date"] != new["date"]:
            return f"payment {i}: an added extra payment moves the date"
        early = sum(amount for day, amount in added.items() if previous < day < old["date"])
        same_day = added[old["date"]]
        previous = old["date"]
        owed = old["principal"] + old["balance"]
        if taken + early == 0:
            if new["interest"] != old["interest"]:
                return f"payment {i}: no extra payment was added before its date, but the interest changes"
        elif new["interest"] > old["interest"]:
            return f"payment {i}: an added extra payment raises the interest"
        elif _nobody_paid_on(data, old["date"]):
            left = max(0, owed - taken - early)
            if 2 * abs(new["interest"] * owed - old["interest"] * left) > owed + left:
                return f"payment {i}: the interest does not go down in proportion to the balance"
        if taken + early + same_day > owed:
            if new["principal"] or new["balance"]:
                return f"payment {i}: the added extra payments cover all that is owed, but something is left"
            return None
        taken += early + same_day
        if new["extra"] != old["extra"] + early + same_day:
            return f"payment {i}: extra does not go up by the {early + same_day} added"
        if new["balance"] != max(0, old["balance"] - taken):
            return f"payment {i}: the balance does not go down by the {taken} added so far"
        if new["balance"] == 0:
            return None
    return None


def _compare_later_loan(data, output, changed, changed_output):
    # Kind 3. "Interest days", "Principal", "Order of events": without its first payments, and with their due date as the
    # start and what is still owed as the principal, the loan goes on just the same.
    dropped = data["count"] - changed["count"]
    if len(output) - dropped != len(changed_output):
        return "the rest of the loan, taken as a loan of its own, has another number of payments"
    for i, (old, new) in enumerate(zip(output[dropped:], changed_output), dropped):
        for key in "date", "extra", "interest", "principal", "balance":
            if old[key] != new[key]:
                return f"payment {i}: {key} is {old[key]}, but {new[key]} if the rest of the loan is a loan of its own"
    return None


def _compare_longer_steps(data, output, changed, changed_output):
    # Kind 3. "Due dates": with k times the months between payments, payment n falls due with the old payment (n - 1) k + 1.
    return _differ(output[::changed["every"] // data["every"]], changed_output, ["date"])


def _compare_close_days(data, output, changed, changed_output):
    # Kind 3. "Payment dates": a new holiday moves only a payment taken on that day: to the next working day after it, or
    # to the one before if the month has no later one. "Interest days", "Order of events": interest goes by due dates, so
    # nothing else changes unless an extra payment lies between the old and the new date.
    added = set(changed["holidays"]) - set(data["holidays"])
    comparable = True
    for i, (old, new) in enumerate(zip(output, changed_output)):
        if old["date"] not in added:
            if new["date"] != old["date"]:
                return f"payment {i}: moves from {old['date']}, which is still a working day"
        else:
            one, two = _day(old["date"]), _day(new["date"])
            later = [one.replace(day=n) for n in range(one.day + 1, _length(one) + 1)]
            if (two > one) != any(_is_open(day, changed["holidays"]) for day in later):
                return f"payment {i}: moves from {one} to {two}, the wrong way"
            low, high = sorted((one, two))
            if any(_is_open(low + n * DAY, changed["holidays"]) for n in range(1, (high - low).days)):
                return f"payment {i}: moves from {one} to {two}, past a working day"
            if any(low.isoformat() <= extra["date"] <= high.isoformat() for extra in data["extras"]):
                comparable = False
        if comparable and (reason := _differ([old], [new], ["extra", "interest", "principal", "balance"])):
            return f"{reason} (number {i}, new holidays)"
    if comparable and len(output) != len(changed_output):
        return "new holidays change the number of payments"
    return None


def _compare_other_rate(data, output, changed, changed_output):
    # Kind 3. "Amount": the interest is in proportion to the rate, apart from the rounding to the nearest cent. Nothing
    # else depends on the rate. The other changes in the input have no effect (see _with_nothing_new).
    if len(output) != len(changed_output):
        return "another rate changes the number of payments"
    if reason := _differ(output, changed_output, ["date", "extra", "principal", "balance"]):
        return reason
    one, two = data["rate"], changed["rate"]
    for i, (old, new) in enumerate(zip(output, changed_output)):
        if 2 * abs(old["interest"] * two - new["interest"] * one) > one + two:
            return f"payment {i}: interest {old['interest']} at rate {one} but {new['interest']} at {two}"
    return None


def _start_day(day):
    """Rule 1 of "Interest days": the last day of a month counts as the 30th."""
    return 30 if day.day == _length(day) else day.day


def _no_days(data):
    """From the 30th to the 31st of one month there are no interest days (rule 2), so the interest is exactly 0."""
    start, due = _day(data["start"]), _day(data["first_due"])
    return (start.year, start.month, start.day, due.day) == (due.year, due.month, 30, 31)


def _wrong_step(data, old, new, days, low, high):
    """Kind 3. "Amount": `days` more interest days on a balance from low to high add balance * rate / 10000 * days / 360,
    apart from the rounding before and after. If there were no days before, only the new rounding is left, and an exact
    half goes to the even cent."""
    steps = [Fraction(balance * data["rate"] * days, FULL) for balance in (low, high)]
    grown = new["interest"] - old["interest"]
    if not min(steps) - 1 <= grown <= max(steps) + 1:
        return f"payment 0: {days} more interest days change the interest by {grown}, not by about {float(steps[0])}"
    if _no_days(data) and low == high:
        off = abs(grown - steps[0])
        if off > Fraction(1, 2) or off == Fraction(1, 2) and new["interest"] % 2:
            return f"payment 0: {days} interest days instead of none add {grown}, not {float(steps[0])} rounded"
    return None


def _compare_move_start(data, output, changed, changed_output):
    # Kind 3. "Interest days": another start changes only the days of the first period: 360 for a year, 30 for a month,
    # 1 for a day, with a month end as the 30th; a first_due on the 31st counts as the 30th only if the start is a 30th.
    # The other changes in the input have no effect (see _with_nothing_new).
    if len(output) != len(changed_output):
        return "another start changes the number of payments"
    if reason := (_differ(output, changed_output, ["date", "extra", "principal", "balance"])
                  or _differ(output[1:], changed_output[1:])):
        return reason
    old, new = _day(data["start"]), _day(changed["start"])
    days = 360 * (old.year - new.year) + 30 * (old.month - new.month) + _start_day(old) - _start_day(new)
    if _day(data["first_due"]).day == 31:
        days += (_start_day(old) == 30) - (_start_day(new) == 30)
    low = high = output[0]["principal"] + output[0]["balance"]
    if not _nobody_paid_on(data, output[0]["date"]):
        high += output[0]["extra"]
    return _wrong_step(data, output[0], changed_output[0], days, low, high)


def _compare_move_due(data, output, changed, changed_output):
    # Kind 3. "Interest days": another first_due changes the days of the first period: 30 for a month, 1 for a day, where
    # the 31st counts as the 30th only if the start is a 30th. There are no extra payments before either date, so the
    # rest of the first payment stays.
    if reason := _differ(output[:1], changed_output[:1], ["extra", "principal", "balance"]):
        return reason
    old, new = _day(data["first_due"]), _day(changed["first_due"])
    days = 360 * (new.year - old.year) + 30 * (new.month - old.month) + new.day - old.day
    if _start_day(_day(data["start"])) == 30:
        days += (old.day == 31) - (new.day == 31)
    return _wrong_step(data, output[0], changed_output[0], days, data["principal"], data["principal"])
