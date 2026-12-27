"""Properties of right answers to library_loans, without a reference answer. Each comment gives the kind and the rule."""
import re
from collections import namedtuple
from datetime import date
from functools import lru_cache

MOST_LOANS, MOST_KINDS, MOST_DATES, MOST_SPAN = 60, 6, 40, 400
FIRST, LAST = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()

# A loan without its member, days as numbers and requests in order; and the entry of a loan in the output.
Loan = namedtuple("Loan", "kind borrowed requests reserved returned")
Row = namedtuple("Row", "due renewals overdue")


# Reading and writing

@lru_cache(maxsize=None)
def _day(text):
    return None if text is None else date.fromisoformat(text).toordinal()


@lru_cache(maxsize=None)
def _text(day):
    return None if day is None else date.fromordinal(day).isoformat()


def _open_test(data):
    """Whether a day is open, as the input says it."""
    closed, opened = set(map(_day, data["closed_dates"])), set(map(_day, data["open_dates"]))
    weekdays = set(data["closed_weekdays"])
    return lambda day: day in opened or not (day in closed or (day - 1) % 7 + 1 in weekdays)


def _loan(entry):
    return Loan(entry["kind"], _day(entry["borrowed"]), tuple(sorted(map(_day, entry["requests"]))),
                _day(entry["reserved"]), _day(entry["returned"]))


def _entry(loan, member, rng):
    requests = [_text(day) for day in loan.requests]
    rng.shuffle(requests)
    return {"member": member, "kind": loan.kind, "borrowed": _text(loan.borrowed), "requests": requests,
            "reserved": _text(loan.reserved), "returned": _text(loan.returned)}


def _rows(output):
    return [Row(_day(row["due"]), row["renewals"], row["overdue"]) for row in output["loans"]]


def _untils(output):
    return {row["member"]: _day(row["until"]) for row in output["suspended"]}


def _by_member(data):
    loans = {}
    for entry in data["loans"]:
        loans.setdefault(entry["member"], []).append(_loan(entry))
    return loans


def _shuffled(items, rng):
    return rng.sample(items, len(items))


# The output of one input

def _is_date(value):
    if type(value) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _shape_problem(data, output):
    # Kind 1 (shape, length). "Objects have exactly the keys shown. Numbers are integers"; one entry per loan.
    if type(output) is not dict or set(output) != {"loans", "suspended"}:
        return "the output is not an object with the keys loans and suspended"
    if type(output["loans"]) is not list or type(output["suspended"]) is not list:
        return "loans and suspended must be lists"
    if len(output["loans"]) != len(data["loans"]):
        return "loans does not have one entry per loan"
    for row in output["loans"]:
        if type(row) is not dict or set(row) != {"due", "renewals", "overdue"}:
            return "an entry of loans has the wrong keys"
        if not _is_date(row["due"]) or type(row["renewals"]) is not int or type(row["overdue"]) is not int:
            return "an entry of loans has a value of the wrong type"
    for row in output["suspended"]:
        if type(row) is not dict or set(row) != {"member", "until"}:
            return "an entry of suspended has the wrong keys"
        if type(row["member"]) is not str or not _is_date(row["until"]):
            return "an entry of suspended has a value of the wrong type"
    return None


def check(data, output):
    """Why `output` can't be right for `data`, or None."""
    if problem := _shape_problem(data, output):
        return problem
    is_open, today, grace = _open_test(data), _day(data["today"]), data["grace"]
    rows = _rows(output)
    first_return, days_owed = {}, {}
    for i, (entry, row) in enumerate(zip(data["loans"], rows)):
        loan, kind = _loan(entry), data["kinds"][entry["kind"]]
        # Kind 1 (a fact about the due date). Due dates are open days.
        if not is_open(row.due):
            return f"loan {i} is due on a closed day"
        # Kind 1 (bound). An item is due on the last day of the loan period or later.
        if row.due < loan.borrowed + kind["days"] - 1:
            return f"loan {i} is due before its loan period ends"
        # Kind 1 (bound). At most `max_renewals` renewals, and none for a request after the day of the reservation.
        in_time = [day for day in loan.requests if loan.reserved is None or day <= loan.reserved]
        if not 0 <= row.renewals <= min(kind["max_renewals"], len(in_time)):
            return f"loan {i} has an impossible number of renewals"
        # Kind 1 (bound). Requests are handled earliest first; a granted one makes the item due at the end of its period or later.
        if row.renewals and row.due < in_time[row.renewals - 1] + kind["renewal_days"] - 1:
            return f"loan {i} is due before its last renewal period ends"
        # Kind 1 (bound). Overdue days up to `grace` are forgiven, so what is left is 0 or more than `grace`.
        if row.overdue != 0 and row.overdue <= grace:
            return f"loan {i} has overdue days that are forgiven"
        # Kind 1 (bound). Overdue days are open days after the due date, up to today or check-in, so no more than calendar days.
        if row.overdue > max(0, (today if loan.returned is None else loan.returned) - row.due):
            return f"loan {i} has more overdue days than there are days after its due date"
        if loan.returned is not None and row.overdue:
            member, day = entry["member"], loan.returned + (not is_open(loan.returned))
            first_return[member] = min(day, first_return.get(member, day))
            days_owed.setdefault(member, []).append((day, row.overdue))

    names = [row["member"] for row in output["suspended"]]
    # Kind 1 (no repeats). One entry for each member.
    if len(set(names)) != len(names):
        return "a member is in suspended twice"
    # Kind 1 (names that occur in the input). Only the return of an item with overdue days causes a suspension.
    for name in names:
        if name not in days_owed:
            return f"{name} is suspended without having returned an item with overdue days"
    # Kind 1 (order). The latest `until` comes first; the same `until` in alphabetical order.
    order = [(-_day(row["until"]), row["member"]) for row in output["suspended"]]
    if order != sorted(order):
        return "suspended is in the wrong order"
    # Kind 2 (total). A member is suspended for as many days as the overdue days of the returned items, one suspension after the
    # other, all after the first check-in. A member who isn't listed has been suspended for no days.
    untils = _untils(output)
    for name, owed in days_owed.items():
        if untils.get(name, first_return[name]) - first_return[name] < sum(days for _, days in owed):
            return f"{name} is suspended for fewer days than the overdue days"
        # Kind 1 (bound). Each suspension begins after the check-in that causes it.
        if untils[name] < max(day + days for day, days in owed):
            return f"the suspension of {name} ends too early for one of the items"
    return None


# The changed inputs

def changes(data, rng):
    """[(name, changed input)]: loans are added, and either all dates are moved or one day is changed."""
    if not data["loans"]:
        return []
    made = [("loans added", _loans_added(data, rng))]
    other = rng.choice((("dates moved", _dates_moved), ("one day changed", _one_day_changed)))
    made.append((other[0], other[1](data, rng)))
    return [(name, changed) for name, changed in made if changed is not None]


def _new_name(taken, rng):
    while True:
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(1, 6)))
        if name not in taken:
            taken.add(name)
            return name


def _loans_added(data, rng):
    """New members with loans that differ in one thing from a loan or a member of `data`, or from each other."""
    today = _day(data["today"])
    kinds = {name: dict(kind) for name, kind in data["kinds"].items()}
    taken = set(kinds)
    of_length = {kind["days"]: name for name, kind in kinds.items()}
    for kind in _shuffled(list(data["kinds"].values()), rng):
        length = kind["renewal_days"]
        if length not in of_length and len(kinds) < MOST_KINDS:
            of_length[length] = _new_name(taken, rng)
            kinds[of_length[length]] = {"days": length, "renewal_days": kind["days"], "max_renewals": kind["max_renewals"]}

    by_member = _by_member(data)
    groups = []  # each a list of new members, and a new member is a tuple of loans
    for loans in by_member.values():
        for loan in loans:
            free = loan._replace(reserved=None)
            steps = [free._replace(requests=loan.requests[:n]) for n in range(len(loan.requests) + 1)]
            for n, request in enumerate(loan.requests):
                group = [(steps[n],), (steps[n + 1],)]
                length = kinds[loan.kind]["renewal_days"]
                if length in of_length:
                    group.append((Loan(of_length[length], request, (), None, None),))
                groups.append(group)
            if loan.reserved is not None:
                groups.append([(steps[sum(day <= loan.reserved for day in loan.requests)],)])
            if loan.requests:
                n = rng.randrange(len(loan.requests))
                groups.append([(loan._replace(reserved=loan.requests[n]),), (steps[n + 1],)])
            if loan.borrowed < today:
                groups.append([(steps[0],), (Loan(loan.kind, loan.borrowed + 1, (), None, None),)])
            if loan.returned is None:
                if not loan.requests or loan.requests[-1] < today:
                    groups.append([(loan._replace(returned=today),)])
            elif loan.returned < today:
                groups.append([(loan,), (loan._replace(returned=loan.returned + 1),)])
        back = sorted((loan for loan in loans if loan.returned is not None), key=lambda loan: loan.returned)
        for n in range(1, len(back)):
            groups.append([tuple(back[:n]), (back[n],), tuple(back[:n + 1])])

    entries = list(data["loans"])
    names, added = set(by_member), {tuple(loans) for loans in by_member.values()}
    for group in _shuffled(groups, rng):
        group = [loans for loans in group if loans not in added]
        if len(entries) + sum(map(len, group)) > MOST_LOANS:
            continue
        for loans in group:
            if loans not in added:
                added.add(loans)
                name = _new_name(names, rng)
                entries += [_entry(loan, name, rng) for loan in loans]
    if len(entries) == len(data["loans"]):
        return None
    return {**data, "kinds": kinds, "loans": _shuffled(entries, rng)}


def _all_days(data):
    days = [_day(data["today"]), *map(_day, data["closed_dates"]), *map(_day, data["open_dates"])]
    for loan in map(_loan, data["loans"]):
        days += [loan.borrowed, *loan.requests]
        days += [day for day in (loan.reserved, loan.returned) if day is not None]
    return min(days), max(days)


def _dates_moved(data, rng):
    """All dates and weekdays moved by the same number of days, another grace, another order, and exceptions that say nothing new."""
    low, high = _all_days(data)
    by = rng.choice([n for n in (*range(-40, 0), *range(1, 41), -366, -365, 365, 366) if low + n >= FIRST and high + n <= LAST])
    is_open = _open_test(data)
    listed = {*map(_day, data["closed_dates"]), *map(_day, data["open_dates"])}
    closed, opened = list(map(_day, data["closed_dates"])), list(map(_day, data["open_dates"]))
    rest = [day for day in range(low, high + 1) if day not in listed]
    for day in rng.sample(rest, min(len(rest), 6)):
        dates = opened if is_open(day) else closed
        if len(dates) < MOST_DATES:
            dates.append(day)

    def moved(day):
        return None if day is None else day + by

    loans = []
    for entry in _shuffled(data["loans"], rng):
        loan = _loan(entry)
        loan = loan._replace(borrowed=loan.borrowed + by, requests=tuple(day + by for day in loan.requests),
                             reserved=moved(loan.reserved), returned=moved(loan.returned))
        loans.append(_entry(loan, entry["member"], rng))
    grace = data["grace"]
    return {
        "today": _text(_day(data["today"]) + by),
        "grace": rng.choice((0, 0, grace - 1, rng.randint(0, grace))) if grace else rng.choice((0, 1, 2, 3, 5)),
        "closed_weekdays": _shuffled([(day - 1 + by) % 7 + 1 for day in data["closed_weekdays"]], rng),
        "closed_dates": [_text(day + by) for day in _shuffled(closed, rng)],
        "open_dates": [_text(day + by) for day in _shuffled(opened, rng)],
        "kinds": {name: dict(data["kinds"][name]) for name in _shuffled(list(data["kinds"]), rng)},
        "loans": loans,
    }


def _one_day_changed(data, rng):
    """An open day becomes closed or a closed day open, and `today` is one day later."""
    low, high = _all_days(data)
    today = _day(data["today"])
    changed = {**data, "loans": _shuffled(data["loans"], rng)}
    if today < LAST and max(high, today + 1) - low <= MOST_SPAN:
        changed["today"] = _text(today + 1)
    listed = {*map(_day, data["closed_dates"]), *map(_day, data["open_dates"])}
    is_open = _open_test(data)
    near = []
    for loan in map(_loan, data["loans"]):
        end = today if loan.returned is None else loan.returned
        near += [day for day in range(max(loan.borrowed, end - 6), end + 1) if day not in listed]
    if near:
        day = rng.choice(near)
        dates = "closed_dates" if is_open(day) else "open_dates"
        if len(data[dates]) < MOST_DATES:
            changed[dates] = _shuffled([*data[dates], _text(day)], rng)
    return changed


# Both outputs

def compare(name, data, output, changed, changed_output):
    """Why `output` for `data` and `changed_output` for `changed` can't both be right, or None."""
    if problem := _shape_problem(data, output) or _shape_problem(changed, changed_output):
        return problem
    return {"loans added": _compare_added, "dates moved": _compare_moved, "one day changed": _compare_day}[name](
        data, output, changed, changed_output)


def _possible(overdue, grace, more, new_grace):
    """What `overdue` can become when there are `more` open days after the due date, and another grace."""
    before = [overdue] if overdue else range(grace + 1)
    return {days + more if days + more > new_grace else 0 for days in before if days + more >= 0}


def _compare_added(data, output, changed, changed_output):
    is_open, today, grace, kinds = _open_test(data), _day(data["today"]), data["grace"], changed["kinds"]
    rows = {}
    # Kind 3 (a new order, items added). Loans don't affect each other, and equal loans have equal entries.
    for source, answer in ((data, output), (changed, changed_output)):
        for entry, row in zip(source["loans"], _rows(answer)):
            if rows.setdefault(_loan(entry), row) != row:
                return "a loan has another entry after loans of other members were added"
    # Kind 3 (items added). Loans of other members don't affect a member's suspension.
    before, after = _untils(output), _untils(changed_output)
    for member in {entry["member"] for entry in data["loans"]}:
        if before.get(member) != after.get(member):
            return f"{member} has another suspension after loans of other members were added"
    return (_compare_periods(rows, kinds, is_open) or _compare_requests(rows, kinds)
            or _compare_returns(rows, is_open, today, grace) or _compare_suspensions(changed, rows, after, is_open))


def _due_by_end(rows, kinds):
    """The due dates of the loans without requests, by the last day of the loan period."""
    return {loan.borrowed + kinds[loan.kind]["days"] - 1: row.due for loan, row in rows.items() if not loan.requests}


def _compare_periods(rows, kinds, is_open):
    due = _due_by_end(rows, kinds)
    for loan, row in rows.items():
        end = loan.borrowed + kinds[loan.kind]["days"] - 1
        # Kind 3 (another kind and day of borrowing). Only the last day of the period matters for the due date.
        if not loan.requests and row.due != due[end]:
            return "two loan periods end on the same day, but the due dates differ"
    for end, day in due.items():
        if (later := due.get(end + 1)) is None:
            continue
        # Kind 3 (a shift). The period ends one day later. If its last day was closed, the item was due on the next open day anyway.
        if not is_open(end) and later != day:
            return "a period that ended on a closed day ends one day later, and the due date changes"
        # Kind 3 (a shift). If its last day was open, the item was due then and is now due later: by one day if that is open.
        if is_open(end) and (later <= day or is_open(end + 1) and later != day + 1):
            return "a period that ended on an open day ends one day later, and the due date doesn't follow"
    return None


def _compare_requests(rows, kinds):
    due = _due_by_end(rows, kinds)
    for loan, row in rows.items():
        kind = kinds[loan.kind]
        if loan.reserved is not None:
            # Kind 3 (a reservation added). It stands in the way of requests on later days only, and refused ones change nothing.
            in_time = tuple(day for day in loan.requests if day <= loan.reserved)
            same = rows.get(loan._replace(requests=in_time, reserved=None))
            if same not in (None, row):
                return "a reservation does something else than refuse the requests after it"
            continue
        if not loan.requests or (old := rows.get(loan._replace(requests=loan.requests[:-1]))) is None:
            continue
        # Kind 3 (a request added after the others). After the due date or `max_renewals` renewals it is refused: nothing changes.
        request = loan.requests[-1]
        if request > old.due or old.renewals >= kind["max_renewals"]:
            if row != old:
                return "a request that must be refused changes the loan"
            continue
        # Kind 3 (a request added after the others). Otherwise it is granted and counted.
        if row.renewals != old.renewals + 1:
            return "a request that must be granted is not counted as one renewal"
        # Kind 3 (the same). If the renewal period ends no later than the due date, the loan keeps its due date.
        end = request + kind["renewal_days"] - 1
        if end <= old.due:
            if row.due != old.due:
                return "a renewal that ends before the due date changes the due date"
        # Kind 3 (the same). If not, the item is due as for a loan period with the same last day, which is among the loans added.
        elif row.due != due.get(end, row.due):
            return "a renewal period and a loan period end on the same day, but the due dates differ"
    return None


def _compare_returns(rows, is_open, today, grace):
    for loan, row in rows.items():
        if loan.returned is None:
            # Kind 3 (the item is returned today). Check-in is today, so nothing changes, or the next open day: one open day more.
            new = rows.get(loan._replace(returned=today))
            more = int(not is_open(today) and row.due < today)
        else:
            # Kind 3 (returned one day later). From a closed day, check-in stays the same. From an open day it moves to the next
            # open day: one overdue day more, unless that is not after the due date.
            new = rows.get(loan._replace(returned=loan.returned + 1))
            more = int(is_open(loan.returned) and row.due <= loan.returned)
        if new is None:
            continue
        if new[:2] != row[:2]:
            return "the day of return changes the due date or the renewals"
        # An item that comes back by its due date had no overdue days to forgive.
        end = today if loan.returned is None else loan.returned
        if new.overdue not in _possible(row.overdue, grace if row.due < end else 0, more, grace):
            return "a later return does not change the overdue days as it should"
    return None


def _compare_suspensions(changed, rows, untils, is_open):
    ends = {}
    for member, loans in _by_member(changed).items():
        late = tuple(sorted((loan for loan in loans if loan.returned is not None and rows[loan].overdue),
                            key=lambda loan: (loan.returned, repr(loan))))
        # Kind 3 (items added). Items still out and items without overdue days cause no suspension, and names don't matter.
        if ends.setdefault(late, untils.get(member)) != untils.get(member):
            return "two members returned the same late items, but their suspensions differ"
    for late, until in ends.items():
        if not late:
            continue
        last = late[-1]
        overdue = rows[last].overdue
        if len(late) == 1:
            # Kind 3 (a late item added for a member without any). It adds a suspension of that many days from the day after check-in.
            if is_open(last.returned) and until != last.returned + overdue:
                return "one late item does not cause a suspension of as many days as it has overdue days"
            # Kind 3 (returned one day later). From a closed day, check-in stays the same.
            later = ends.get((last._replace(returned=last.returned + 1),), until)
            if not is_open(last.returned) and until != later:
                return "a return on a closed day and one on the day after it cause different suspensions"
            continue
        # Kind 3 (a late item added after the others). Its suspension begins after the earlier one ends, or as it would alone.
        earlier, alone = ends.get(late[:-1]), ends.get((last,))
        if earlier is not None and alone is not None and until != max(earlier + overdue, alone):
            return "one more late item does not extend the suspension as it should"
    return None


def _compare_moved(data, output, changed, changed_output):
    by = min(_day(entry["borrowed"]) for entry in changed["loans"]) - min(_day(entry["borrowed"]) for entry in data["loans"])
    grace, new_grace = data["grace"], changed["grace"]
    new_rows = {_loan(entry): row for entry, row in zip(changed["loans"], _rows(changed_output))}
    signs = {}
    for entry, row in zip(data["loans"], _rows(output)):
        loan = _loan(entry)
        new = new_rows[Loan(loan.kind, loan.borrowed + by, tuple(day + by for day in loan.requests),
                            None if loan.reserved is None else loan.reserved + by,
                            None if loan.returned is None else loan.returned + by)]
        # Kind 3 (a shift, a new order, exceptions that say nothing new). The due date moves along, the renewals stay.
        if new.due != row.due + by or new.renewals != row.renewals:
            return "all dates are moved, and a due date or the renewals don't follow"
        # Kind 3 (another grace). Up to `grace` overdue days are forgiven; if there are more, none are.
        if new.overdue not in _possible(row.overdue, grace, 0, new_grace):
            return "with another grace, the overdue days are not forgiven as they should be"
        if row.overdue not in _possible(new.overdue, new_grace, 0, grace):
            return "with another grace, the overdue days are not forgiven as they should be"
        if loan.returned is not None:
            signs.setdefault(entry["member"], set()).add((new.overdue > row.overdue) - (new.overdue < row.overdue))
    before, after = _untils(output), _untils(changed_output)
    for member, sign in signs.items():
        old, new = before.get(member, 0), after.get(member, 0)
        old += by if old else 0
        # Kind 3 (a shift). With the same overdue days, the suspension moves along.
        if sign == {0} and new != old:
            return "all dates are moved, and a suspension doesn't follow"
        # Kind 3 (another grace). More late items can't end a suspension earlier, fewer can't end it later.
        if -1 not in sign and new < old or 1 not in sign and new > old:
            return "with another grace, a suspension changes in the wrong direction"
    return None


def _compare_day(data, output, changed, changed_output):
    was_open, is_open = _open_test(data), _open_test(changed)
    today, new_today, grace = _day(data["today"]), _day(changed["today"]), data["grace"]
    day = next((_day(text) for key in ("closed_dates", "open_dates") for text in set(changed[key]) - set(data[key])), None)
    new_rows = {_loan(entry): row for entry, row in zip(changed["loans"], _rows(changed_output))}
    same = {}
    for entry, row in zip(data["loans"], _rows(output)):
        loan, new = _loan(entry), new_rows[_loan(entry)]
        untouched = day is None or day < loan.borrowed or day > row.due
        if entry["member"] not in same:
            same[entry["member"]] = True
        if not untouched:
            same[entry["member"]] &= loan.returned is None
            continue
        # Kind 3 (one day opened or closed). A day before the loan or after its due date has no effect on due date and renewals.
        if new[:2] != row[:2]:
            return "a day outside the loan is opened or closed, or today is later, and the due date or renewals change"
        # Kind 3 (one day opened or closed). After the due date and before the return it is one overdue day more or less. On the day
        # of return or later, only the day of check-in can change, which counts as one day as before.
        end = new_today if loan.returned is None else loan.returned
        more = 0
        if day is not None and row.due < day and (day < end if loan.returned is not None else day <= today):
            more = 1 if is_open(day) else -1
        # Kind 3 (today one day later). For an item still out that is one overdue day more, if it is open and after the due date.
        if loan.returned is None and new_today > today and is_open(new_today) and new_today > row.due:
            more += 1
        old_end = today if loan.returned is None else loan.returned
        if new.overdue not in _possible(row.overdue, grace if row.due < old_end else 0, more, grace):
            return "a day is opened or closed, or today is later, and the overdue days don't follow"
        if loan.returned is not None:
            check_in_stays = day is None or day < loan.returned or day > loan.returned and was_open(loan.returned)
            same[entry["member"]] &= new.overdue == row.overdue and check_in_stays
    before, after = _untils(output), _untils(changed_output)
    for member, unchanged in same.items():
        # Kind 3 (the same changes). With the same overdue days and days of check-in, the suspension stays, whatever `today` is.
        if unchanged and before.get(member) != after.get(member):
            return "nothing changed for a member's returned items, but the suspension did"
    return None
