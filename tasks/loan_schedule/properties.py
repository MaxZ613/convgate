"""What must hold for any right answer. The number before each property is its kind in the brief."""
from calendar import monthrange
from datetime import date, timedelta
from math import gcd

DAY = timedelta(days=1)
KEYS = {"date", "extra", "interest", "principal", "balance"}
WHOLE_YEAR = 3600000  # 10000 basis points times 360 days


def _day(text):
    return date.fromisoformat(text)


def _closed(day, data):
    return day.weekday() >= 5 or day.isoformat() in data["holidays"]


def _month(day):
    return day.year * 12 + day.month


def check(data, output):
    # 1, "a list with one object per payment", "integers", nothing below 0: shape and bounds.
    if type(output) is not list or not 1 <= len(output) <= data["count"]:
        return "not a list of 1 to count payments"
    for row in output:
        if type(row) is not dict or set(row) != KEYS or type(row["date"]) is not str:
            return "a payment does not have the right keys"
        if any(type(row[key]) is not int or row[key] < 0 for key in KEYS - {"date"}):
            return "an amount is not a whole number from 0"
        if _day(row["date"]).isoformat() != row["date"]:
            return "a date is not written YYYY-MM-DD"
    # 2, "the balance starts at principal", less the extra payments and principal parts: what goes off the balance is
    # what was paid.
    owed = data["principal"]
    for row in output:
        if owed - row["extra"] - row["principal"] != row["balance"]:
            return "the balance does not go down by what was paid"
        owed = row["balance"]
    # 1, "the schedule ends with the first payment after which the balance is 0", and the last one repays the rest.
    if output[-1]["balance"] != 0 or any(row["balance"] == 0 for row in output[:-1]):
        return "the schedule does not end with the first balance of 0"
    # 1, "it is the same for the whole loan": the parts before the last payment are equal, and all of them together are
    # not more than the loan.
    parts = {row["principal"] for row in output[:-1]}
    if len(parts) > 1:
        return "the regular principal part changes"
    if len(output) < data["count"] and output[-1]["principal"] * data["count"] > data["principal"]:
        return "a principal part is larger than the regular one"
    if parts and max(parts) * data["count"] > data["principal"]:
        return "the regular principal part is too large"
    first = _day(data["first_due"])
    for n, row in enumerate(output):
        day = _day(row["date"])
        # 1, "not working days": no payment on a weekend or holiday.
        if _closed(day, data):
            return f"payment {n} is not on a working day"
        # 1, the payment stays in the calendar month of its due date, `every` months after the one before.
        if _month(day) != _month(first) + n * data["every"]:
            return f"payment {n} is in the wrong month"
    # 1, "otherwise the next working day after it": the first payment is only taken early if the month has no working day
    # left. A bound: it says nothing about which day it is.
    left = [first + n * DAY for n in range(monthrange(first.year, first.month)[1] - first.day + 1)]
    if _day(output[0]["date"]) < first and any(not _closed(day, data) for day in left):
        return "the first payment is taken before it is due"
    # 2, extra payments: the payments up to the last one that leaves something owed have used every extra payment made
    # by then, as nothing was too much yet. In all, no more is used than was paid by the last payment date.
    def paid(until):
        return sum(extra["amount"] for extra in data["extras"] if extra["date"] <= until)

    if len(output) > 1 and sum(row["extra"] for row in output[:-1]) != paid(output[-2]["date"]):
        return "extra payments were lost or counted twice"
    if sum(row["extra"] for row in output) > paid(output[-1]["date"]):
        return "more extra payments were used than made"
    return None


def _early(data):
    """No extra payment is made in or after the month of the first payment, so all come before every payment date."""
    return all(extra["date"][:7] < data["first_due"][:7] for extra in data["extras"])


def _due(data, n):
    first = _day(data["first_due"])
    years, month = divmod(first.month - 1 + n * data["every"], 12)
    return date(first.year + years, month + 1, min(first.day, monthrange(first.year + years, month + 1)[1]))


def _multiple(data):
    return WHOLE_YEAR // gcd(data["rate"], WHOLE_YEAR)


def changes(data, rng):
    found = []
    if len(data["extras"]) < 20:
        days = []
        for _ in range(6):
            day = _due(data, rng.randrange(data["count"]))
            if rng.random() < 0.4:
                day += rng.choice([-3, -2, -1, 1, 2, 3]) * DAY
            if data["start"] < day.isoformat() and day.year <= 2099:
                days.append(day)
        days.sort(key=lambda day: _closed(day, data))  # rather one on which a payment may be taken
        if days:
            amount = rng.choice([1, data["principal"] // data["count"], data["principal"] // 5 + 1,
                                 rng.randint(1, data["principal"]), 10**9])
            extra = {"date": rng.choice(days[:3]).isoformat(), "amount": amount}
            found.append(("extra added", {**data, "extras": data["extras"] + [extra]}))

    times = [m for m in range(2, 13) if m * data["every"] <= 12 and m < data["count"]]
    if times:
        m = rng.choice(times[:3] + times[:1] * 3)
        found.append(("fewer payments", {**data, "every": data["every"] * m, "count": (data["count"] - 1) // m + 1}))

    k = _multiple(data) if data["rate"] else 0
    if k and data["principal"] * k <= 10**9:
        extras = [{"date": extra["date"], "amount": min(extra["amount"], data["principal"]) * k}
                  for extra in data["extras"]]
        found.append(("multiplied", {**data, "principal": data["principal"] * k, "extras": extras}))

    start, first = _day(data["start"]), _day(data["first_due"])
    options = []
    if len(data["holidays"]) < 10:
        options.append("holiday")
    if _early(data):
        if start.day <= 27 and first.day <= 27:
            options += ["months"] * 6
        if first.day >= 30 and start < first.replace(day=30) and monthrange(first.year, first.month)[1] == 31:
            options += ["day 30 or 31"] * 6
    option = rng.choice(options) if options else None
    if option == "holiday":
        day = _due(data, rng.randrange(data["count"]))
        while _closed(day, data) and day.year < 2100 and rng.random() < 0.95:
            day += DAY
        if day.year < 2100 and day.isoformat() not in data["holidays"]:
            found.append(("holiday added", {**data, "holidays": data["holidays"] + [day.isoformat()]}))
    elif option == "months":
        last = _month(first) + (data["count"] - 1) * data["every"]
        by = rng.randint(2000 * 12 + 1 - _month(start), 2099 * 12 + 12 - last)

        def moved(day):
            years, month = divmod(day.month - 1 + by, 12)
            return date(day.year + years, month + 1, day.day)

        new = moved(start)
        extras = [{"date": (new + DAY).isoformat(), "amount": extra["amount"]} for extra in data["extras"]]
        changed = {**data, "start": new.isoformat(), "first_due": moved(first).isoformat(), "holidays": [],
                   "extras": extras}
        if _early(changed):
            found.append(("other months", changed))
    elif option == "day 30 or 31":
        found.append(("day 30 or 31", {**data, "first_due": first.replace(day=61 - first.day).isoformat()}))
    return found


def _money(rows):
    return [{key: row[key] for key in row if key != "date"} for row in rows]


def _half_even(top, bottom):
    whole, rest = divmod(top, bottom)
    return whole + (2 * rest > bottom or 2 * rest == bottom and whole % 2)


def _in_proportion(i, before, row, data, new_before, new_row, new_data):
    """interest = balance * ..., so for the same period the interest goes up and down with the balance it is worked out on.
    Only for payments without an extra payment on the day itself: then all of `extra` came off the balance first."""
    if any(extra["date"] == row["date"] for extra in data["extras"] + new_data["extras"]):
        return True
    one, two = before - row["extra"], new_before - new_row["extra"]
    return 2 * abs(row["interest"] * two - new_row["interest"] * one) <= one + two


def compare(name, data, output, changed, changed_output):
    if name == "extra added":
        return _extra_added(data, output, changed, changed_output)
    if name == "fewer payments":
        # 3, "payment number n is due (n - 1) * every months after first_due": with `every` times m, payment n is due when
        # payment (n - 1) * m + 1 was. The first payment does not change, apart from its principal part.
        m = changed["every"] // data["every"]
        for row, new in zip(output[::m], changed_output):
            if row["date"] != new["date"]:
                return "a payment due on the same day is taken on another date when payments are further apart"
        if any(output[0][key] != changed_output[0][key] for key in ("extra", "interest")):
            return "the first period changes when later payments are further apart"
        return None
    if name == "multiplied":
        # 3, "worked out exactly and rounded once, to the nearest cent, an exact half to the even cent": the loan and extra
        # payments are multiplied by k, so every amount is. k is such that the multiplied interest is a whole number of
        # cents, so dividing it by k and rounding that must give the interest of the smaller loan.
        k = _multiple(data)
        whole = data["principal"] % data["count"] == 0  # else the regular part is rounded, and only payment 1 compares
        if whole and len(output) != len(changed_output):
            return "a multiplied loan has another number of payments"
        for row, new in list(zip(output, changed_output))[:None if whole else 1]:
            if row["date"] != new["date"] or row["extra"] * k != new["extra"]:
                return "multiplying all amounts changed a date, or an extra payment by another factor"
            if whole and row["balance"] * k != new["balance"]:
                return "multiplying all amounts multiplied a balance by another factor"
            if row["interest"] != _half_even(new["interest"], k):
                return "the interest is not that of the multiplied loan, divided and rounded half to even"
        return None
    if name == "holiday added":
        # 3, "a payment is taken on its due date if that is a working day, and otherwise the next": a new holiday moves
        # only a payment that would have been taken on it. Without extra payments in between, no amount changes.
        day = changed["holidays"][-1]
        for row, new in zip(output, changed_output):
            if row["date"] != day and row["date"] != new["date"]:
                return "a new holiday moved a payment of another day"
        if _early(data) and _money(output) != _money(changed_output):
            return "a new holiday changed an amount"
        return None
    if name == "other months":
        # 3, "counts every month as 30 days": with no date at a month end and all extra payments before the first payment,
        # moving the loan by whole months changes no amount.
        return None if _money(output) == _money(changed_output) else "moving the loan by whole months changed an amount"
    # 3, "day 30 or 31". Both dates count as day 30, or as the last day of a shorter month, in every period that starts at a
    # due date. Only the first period can be longer for day 31, never shorter. Extra payments are all made before.
    if _money(output)[1:] != _money(changed_output)[1:]:
        return "a loan due on day 31 has other amounts than one due on day 30"
    one, two = (output, changed_output) if data["first_due"] < changed["first_due"] else (changed_output, output)
    return "a longer first period has less interest" if one[0]["interest"] > two[0]["interest"] else None


def _extra_added(data, output, changed, changed_output):
    # 3, "order of events": an extra payment that is added comes off the balance at the first payment on or after its date.
    # The payments before that don't change. If it is dated on the payment date, it comes off after the interest.
    extra = changed["extras"][-1]
    amount = extra["amount"]
    at = next((n for n, row in enumerate(output) if row["date"] >= extra["date"]), None)
    if at is None or output[at]["date"] != extra["date"] and output[at]["principal"] == 0:
        # After the last payment it is ignored. (Before a last payment for which nothing was owed: not compared.)
        return "an extra payment after the last payment is not ignored" if at is None and output != changed_output else None
    if output[:at] != changed_output[:at]:
        return "an extra payment changed an earlier payment"
    if len(changed_output) <= at:
        return "an extra payment ended the schedule before it was made"
    row, new = output[at], changed_output[at]
    if row["date"] != new["date"]:
        return "an extra payment moved a payment date"
    if row["date"] == extra["date"] and row["interest"] != new["interest"]:
        return "an extra payment made on the payment date changed the interest of that payment"
    if new["interest"] > row["interest"]:
        return "an extra payment raised the interest"
    before = output[at - 1]["balance"] if at else data["principal"]
    if not _in_proportion(at, before, row, data, before, new, changed):
        return "the interest does not go down with the balance"
    if amount > row["balance"]:
        return None if new["balance"] == 0 else "an extra payment that pays off the rest leaves something owed"
    if new["extra"] != row["extra"] + amount or new["principal"] != row["principal"]:
        return "an extra payment is not added to `extra`, or changes the principal part"
    for n in range(at + 1, min(len(output), len(changed_output))):
        old, now = output[n], changed_output[n]
        if old["date"] != now["date"] or now["interest"] > old["interest"]:
            return "an extra payment moved a later payment date or raised later interest"
        if not _in_proportion(n, output[n - 1]["balance"], old, data, changed_output[n - 1]["balance"], now, changed):
            return "later interest does not go down with the balance"
    return "an extra payment made the schedule longer" if len(changed_output) > len(output) else None
