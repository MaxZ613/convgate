"""What must hold for any right answer of library_loans, without following a loan.

Kinds: 1 a fact about the output, 2 a conserved total, 3 how the output follows a change of the input.
"""
import copy
from collections import defaultdict
from datetime import date, timedelta

ROW, SUSPENSION = {"due", "renewals", "overdue"}, {"member", "until"}


def number(text):
    return date.fromisoformat(text).toordinal()


def text(n):
    return str(date.fromordinal(n))


def is_date(value):
    try:
        return type(value) is str and text(number(value)) == value
    except ValueError:
        return False


def is_open(data, n):
    """Open days: whether the library is open on a day."""
    if text(n) in data["open_dates"]:
        return True
    return text(n) not in data["closed_dates"] and date.fromordinal(n).isoweekday() not in data["closed_weekdays"]


def check(data, output):
    # kind 1 (Output): shape
    if type(output) is not dict or set(output) != {"loans", "suspended"}:
        return "not an object with the keys loans and suspended"
    rows, suspended = output["loans"], output["suspended"]
    if type(rows) is not list or type(suspended) is not list or len(rows) != len(data["loans"]):
        return "not one entry per loan"
    late = defaultdict(list)
    for loan, row in zip(data["loans"], rows):
        if type(row) is not dict or set(row) != ROW or not is_date(row["due"]) or (
                type(row["renewals"]) is not int or type(row["overdue"]) is not int):
            return "an entry of loans has the wrong shape"
        kind, due = data["kinds"][loan["kind"]], number(row["due"])
        # kind 1 (Due date): a bound; no renewal makes the first loan period shorter
        if due < number(loan["borrowed"]) + kind["days"] - 1:
            return "an item is due before the end of its loan period"
        # kind 1 (Due date, Renewals): items are due on open days only
        if not is_open(data, due):
            return "an item is due on a day that isn't open"
        # kind 1 (Renewals): bounds on the renewals
        if not 0 <= row["renewals"] <= min(kind["max_renewals"], len(loan["requests"])):
            return "more renewals than allowed or asked for"
        # kind 1 (Overdue days): no more days than there are, and none of a loan that ended by its due date
        if row["overdue"] < 0 or loan["returned"] is None and row["overdue"] > max(0, number(data["today"]) - due):
            return "more overdue days than days since the due date"
        if loan["returned"] is not None and number(loan["returned"]) <= due and row["overdue"]:
            return "overdue though it was returned in time"
        # kind 1 (Overdue days): at most `grace` of them are never left standing
        if 0 < row["overdue"] <= data["grace"]:
            return "overdue days within the grace are not forgiven"
        if loan["returned"] is not None and row["overdue"]:
            late[loan["member"]].append((number(loan["returned"]), row["overdue"]))
    for entry in suspended:
        if type(entry) is not dict or set(entry) != SUSPENSION or not is_date(entry["until"]):
            return "an entry of suspended has the wrong shape"
    # kind 1 (Suspensions, Output): one entry for each member who returned something late, in order
    if sorted(entry["member"] for entry in suspended) != sorted(late):
        return "suspended doesn't have the members with a late return"
    order = [(-number(entry["until"]), entry["member"]) for entry in suspended]
    if order != sorted(order):
        return "suspended is not in order"
    # kind 2 (Suspensions): they never overlap, so all days of a member fit between the first return and `until`; a bound
    for entry in suspended:
        found = late[entry["member"]]
        if number(entry["until"]) < min(day for day, _ in found) + sum(days for _, days in found):
            return "the suspensions of a member don't fit before the last day"
    return None


# ---- changes ----

def dates(data):
    found = [data["today"], *data["closed_dates"], *data["open_dates"]]
    for loan in data["loans"]:
        found += [loan["borrowed"], *loan["requests"], *(loan[key] for key in ("reserved", "returned") if loan[key])]
    return [number(day) for day in found]


def same(data, rng):
    """Many edits at once, none of which has an effect."""
    new = copy.deepcopy(data)
    today, known = number(data["today"]), dates(data)
    for loan in new["loans"]:
        requests, returned = [number(day) for day in loan["requests"]], loan["returned"] and number(loan["returned"])
        kind = new["kinds"][loan["kind"]]
        latest, before = max(requests, default=number(loan["borrowed"])), min(today + 1, returned or today + 1)
        if loan["reserved"] is None:
            # Renewals: a reservation on the day of a request, or later, doesn't stand in its way
            if rng.random() < 0.6:
                loan["reserved"] = text(latest if rng.random() < 0.7 else rng.randint(latest, today))
        else:
            # Renewals: a request later than the reservation is refused, which changes nothing
            free = [n for n in range(number(loan["reserved"]) + 1, before) if n not in requests]
            for n in rng.sample(free, min(len(free), 10 - len(requests), rng.randint(0, 2))):
                loan["requests"].append(text(n))
        # Overdue days: an item returned on a closed day is checked in on the next open day
        if returned and rng.random() < 0.5:
            while not is_open(data, returned):
                returned += 1
            if returned <= today:
                loan["returned"] = text(returned)
        rng.shuffle(loan["requests"])
    # Renewals: a limit that no loan can reach may as well be another one
    for name, kind in new["kinds"].items():
        most = max([len(loan["requests"]) for loan in new["loans"] if loan["kind"] == name] or [0])
        if kind["max_renewals"] >= most:
            kind["max_renewals"] = rng.randint(most, 10)
    # Open days: a weekday is closed, or all its dates are, except the open ones (over all days that can matter)
    last = today + max(max(kind["days"], kind["renewal_days"]) for kind in data["kinds"].values())
    while not is_open(data, last):
        last += 1
    first = min(known)
    for weekday in rng.sample(data["closed_weekdays"], len(data["closed_weekdays"])):
        all_days = [text(n) for n in range(first, max(last, *known) + 1) if date.fromordinal(n).isoweekday() == weekday]
        shut = [day for day in all_days if day not in new["open_dates"] and day not in new["closed_dates"]]
        if len(new["closed_dates"]) + len(shut) <= 40 and max(last, *known) - first <= 400:
            new["closed_weekdays"].remove(weekday)
            new["closed_dates"] += shut
            new["open_dates"] = [day for day in new["open_dates"] if day not in all_days]
    # Open days: opening a day that is open, or closing one that is closed, changes nothing
    for n in rng.sample(range(first, today + 1), min(6, today - first + 1)):
        day = text(n)
        if day not in new["open_dates"] and day not in new["closed_dates"]:
            place = new["open_dates"] if is_open(data, n) else new["closed_dates"]
            if len(place) < 40:
                place.append(day)
    for name in ("closed_dates", "open_dates", "closed_weekdays"):
        rng.shuffle(new[name])
    return new


def renewed(data, rng):
    """Loans get one more request, whose renewal period lies within the loan period; or one that is too late."""
    new = copy.deepcopy(data)
    today = number(data["today"])
    for loan in new["loans"]:
        kind, borrowed = data["kinds"][loan["kind"]], number(loan["borrowed"])
        last = borrowed + kind["days"] - 1
        until = min(today, number(loan["returned"]) - 1 if loan["returned"] else today)
        early = range(borrowed + 1, min(until, last - kind["renewal_days"] + 1, number(loan["reserved"] or data["today"])) + 1)
        free = [text(n) for n in early if text(n) not in loan["requests"]]
        if free and kind["max_renewals"] > len(loan["requests"]) and len(loan["requests"]) < 10:
            loan["requests"].append(rng.choice(free))
        elif not loan["requests"] and last < until and is_open(data, last):
            loan["requests"].append(text(rng.choice([last + 1, last + 1, rng.randint(last + 1, until)])))
    return new


def closing(data, rng):
    """One or two open days are closed: the last day of a loan period, or a day on which something was out."""
    new = copy.deepcopy(data)
    today, ends = number(data["today"]), []
    for loan in data["loans"]:
        if not loan["requests"]:
            ends.append(number(loan["borrowed"]) + data["kinds"][loan["kind"]]["days"] - 1)
    first, last = min(dates(data)), max(dates(data))
    ends = [n for n in ends if first <= n <= last and is_open(data, n)]
    between = [n for n in range(max(first, today - 25), today + 1) if is_open(data, n)]
    days = {rng.choice(ends)} if ends else set()
    if between and rng.random() < 0.6:
        days.add(rng.choice(between))
    days = [text(n) for n in sorted(days)]
    if not days or len(data["closed_dates"]) > 38:
        return None
    new["open_dates"] = [day for day in data["open_dates"] if day not in days]
    new["closed_dates"] += days
    return new


def grace(data, rng):
    new = copy.deepcopy(data)
    new["grace"] = rng.choice([n for n in (0, 0, 1, 2, 4, 10) if n != data["grace"]])
    return new


def later(data, rng):
    new = copy.deepcopy(data)
    day = number(data["today"]) + rng.randint(1, 30)
    if day - min(dates(data)) > 400 or text(day) > "2099-12-31":
        return None
    new["today"] = text(day)
    return new


def twice(data, rng):
    """The loan each member returned last comes in twice, some loans come in for new members, all in another order."""
    if any(loan["member"].startswith("new") for loan in data["loans"]):
        return None
    last = {}
    for loan in data["loans"]:
        if loan["returned"] and loan["returned"] >= last.get(loan["member"], loan)["returned"]:
            last[loan["member"]] = loan
    solo = [loan for loan in data["loans"] if loan["returned"]]
    solo = [loan | {"member": "new" + chr(97 + n)} for n, loan in enumerate(rng.sample(solo, min(5, len(solo))))]
    loans = copy.deepcopy([*last.values(), *solo, *reversed(data["loans"])])
    return data | {"loans": loans} if len(loans) <= 60 else None


def changes(data, rng):
    made = [same, renewed, rng.choice([closing, closing, twice]), rng.choice([twice, grace, later])]
    made = [(change.__name__, change(data, rng)) for change in dict.fromkeys(made)]
    rng.shuffle(made)
    return [(name, copy.deepcopy(new)) for name, new in made if new and new != data]


def compare(name, data, output, changed, changed_output):
    return globals()["compare_" + name](data, output, changed, changed_output)


def compare_same(data, output, changed, changed_output):
    # kind 3: no edit made may have an effect; the rules are named in same()
    return None if output == changed_output else "a change without effect changed the answer"


def compare_renewed(data, output, changed, changed_output):
    # kind 3 (Overdue days, Suspensions): no due date changes, so these stay
    if output["suspended"] != changed_output["suspended"]:
        return "renewals that don't move a due date changed the suspensions"
    for loan, more, row, new in zip(data["loans"], changed["loans"], output["loans"], changed_output["loans"]):
        # kind 3 (Renewals): a renewal period that ends within the loan period keeps the due date and is counted;
        # a request after the due date changes nothing
        first = number(loan["borrowed"]) + data["kinds"][loan["kind"]]["days"] - 1
        added = [day for day in more["requests"] if day not in loan["requests"]]
        if new != row | {"renewals": row["renewals"] + (bool(added) and number(added[0]) <= first)}:
            return "one more request should have been counted, or refused, and nothing else"
    return None


def compare_closing(data, output, changed, changed_output):
    days = [number(day) for day in changed["closed_dates"] if day not in data["closed_dates"]]
    for loan, row, new in zip(data["loans"], output["loans"], changed_output["loans"]):
        due, borrowed = number(row["due"]), number(loan["borrowed"])
        # kind 3 (Due date): no due date gets earlier, and one that is on a closed day now gets later
        if number(new["due"]) < due or due in days and number(new["due"]) == due:
            return "closing a day didn't move a due date to a later day"
        # kind 3 (Due date): the item is due on the last day of the period if it is open, so closing that day matters
        if not loan["requests"] and borrowed + data["kinds"][loan["kind"]]["days"] - 1 in days and new["due"] == row["due"]:
            return "closing the last day of a loan period didn't move the due date"
        # kind 3 (Overdue days): closing days after the due date and before the return takes them off the overdue days
        end = number(loan["returned"]) - 1 if loan["returned"] else number(data["today"])
        if all(day < borrowed or due < day <= end for day in days):
            left = max(0, row["overdue"] - sum(due < day for day in days))
            if new != row | {"overdue": left if left > data["grace"] else 0}:
                return "closed days were not taken off the overdue days"
    return None


def compare_grace(data, output, changed, changed_output):
    low, high = (output, changed_output) if data["grace"] < changed["grace"] else (changed_output, output)
    most = max(data["grace"], changed["grace"])
    for few, many in zip(low["loans"], high["loans"]):
        # kind 3 (Overdue days): a larger grace takes away the overdue days it covers, and no others
        if many != few | {"overdue": few["overdue"] if few["overdue"] > most else 0}:
            return "another grace did more or less than forgive overdue days"
    return None


def compare_later(data, output, changed, changed_output):
    # kind 3 (Suspensions): they come from returned items, which don't depend on `today`
    if output["suspended"] != changed_output["suspended"]:
        return "a later today changed the suspensions"
    passed = number(changed["today"]) - number(data["today"])
    for loan, row, new in zip(data["loans"], output["loans"], changed_output["loans"]):
        # kind 3 (Overdue days): only items that are still out get more overdue days, and no more than days went by
        more = new["overdue"] - row["overdue"]
        if new != row | {"overdue": new["overdue"]} or more < 0 or more and loan["returned"]:
            return "a later today changed a due date or a returned loan"
        if row["overdue"] and more > passed:
            return "more overdue days came in than days went by"
    return None


def compare_twice(data, output, changed, changed_output):
    # kind 3 (Output): each loan has its own entry, whatever the others are
    count, extra = len(data["loans"]), len(changed["loans"]) - len(data["loans"])
    if changed_output["loans"][extra:] != output["loans"][::-1]:
        return "more loans in another order changed the entries of the others"
    until = {entry["member"]: number(entry["until"]) for entry in output["suspended"]}
    after = {entry["member"]: number(entry["until"]) for entry in changed_output["suspended"]}
    for loan, row in zip(changed["loans"][:extra], changed_output["loans"]):
        name, days, returned = loan["member"], row["overdue"], number(loan["returned"])
        if not name.startswith("new"):
            # kind 3 (Suspensions): the second one begins right after the first, so it adds its days
            if name in until and after.get(name) != until[name] + days:
                return "a second suspension didn't add its days to the last one"
        elif days and is_open(data, returned) and after.get(name) != returned + days:
            # kind 3 (Suspensions): a new member's only one begins on the day after check-in
            return "a single suspension doesn't begin on the day after check-in"
    return None
