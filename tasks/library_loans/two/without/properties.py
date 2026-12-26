"""Properties of a right answer, for a grader without a reference answer. Kinds 1, 2 and 3 are those of BRIEF.md."""
import copy
from datetime import date

FIRST, LAST = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()
SPAN = 400


def _number(text):
    return date.fromisoformat(text).toordinal()


def _text(day):
    return date.fromordinal(day).isoformat()


def _is_date(value):
    try:
        return type(value) is str and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


class _Calendar:
    """Which days are open, from the section Open days."""

    def __init__(self, data):
        self.weekdays = set(data["closed_weekdays"])
        self.closed = set(map(_number, data["closed_dates"]))
        self.opened = set(map(_number, data["open_dates"]))

    def is_open(self, day):
        return day in self.opened or (day not in self.closed and (day - 1) % 7 + 1 not in self.weekdays)

    def next_open(self, day):
        while not self.is_open(day):
            day += 1
        return day

    def count(self, after, to):
        """The open days after `after`, up to and including `to`."""
        return sum(map(self.is_open, range(after + 1, to + 1)))


def _all_days(data):
    texts = [data["today"], *data["closed_dates"], *data["open_dates"]]
    for loan in data["loans"]:
        texts += [loan["borrowed"], *loan["requests"]]
        texts += [loan[key] for key in ("reserved", "returned") if loan[key]]
    return [_number(text) for text in texts]


def _room(data):
    """The first and last day that may be added to the input."""
    days = _all_days(data)
    return max(FIRST, max(days) - SPAN), min(LAST, min(days) + SPAN)


# ---------------------------------------------------------------- one output

def check(data, output):
    # Kind 1 (shape): "Objects have exactly the keys shown. Numbers are integers"; one entry per loan.
    if type(output) is not dict or set(output) != {"loans", "suspended"}:
        return "not an object with the keys loans and suspended"
    if type(output["loans"]) is not list or len(output["loans"]) != len(data["loans"]):
        return "loans is not a list with one entry per loan"
    if type(output["suspended"]) is not list:
        return "suspended is not a list"
    for row in output["loans"]:
        if type(row) is not dict or set(row) != {"due", "renewals", "overdue"}:
            return "a loan entry has the wrong keys"
        if not _is_date(row["due"]) or type(row["renewals"]) is not int or type(row["overdue"]) is not int:
            return "a loan entry has a value of the wrong type"
    for row in output["suspended"]:
        if type(row) is not dict or set(row) != {"member", "until"}:
            return "a suspended entry has the wrong keys"
        if type(row["member"]) is not str or not _is_date(row["until"]):
            return "a suspended entry has a value of the wrong type"

    calendar, today, grace = _Calendar(data), _number(data["today"]), data["grace"]
    late = {}
    for i, (loan, row) in enumerate(zip(data["loans"], output["loans"])):
        kind, due, overdue = data["kinds"][loan["kind"]], _number(row["due"]), row["overdue"]
        # Kind 1 (fact): an item is always due on an open day.
        if not calendar.is_open(due):
            return f"loan {i}: due on a closed day"
        # Kind 1 (bound): the item is due on the last day of the loan period or later, never earlier.
        if due < _number(loan["borrowed"]) + kind["days"] - 1:
            return f"loan {i}: due before the loan period ends"
        # Kind 1 (bound): at most max_renewals renewals, each granted for a request.
        if not 0 <= row["renewals"] <= min(kind["max_renewals"], len(loan["requests"])):
            return f"loan {i}: an impossible number of renewals"
        # Kind 1 (fact): no more than `grace` overdue days are forgiven, so a number from 1 to grace can't be reported.
        if overdue < 0 or 0 < overdue <= grace:
            return f"loan {i}: this number of overdue days is impossible or forgiven"
        # Kind 1 (bound): overdue days are different days after the due date, up to the return or today. A closed day of
        # return is itself not an overdue day, and the day of check-in takes its place.
        end = _number(loan["returned"]) if loan["returned"] else today
        if overdue > max(0, end - due):
            return f"loan {i}: more overdue days than days since the due date"
        # Kind 1 (bound): the day of check-in is an open day, so an item returned after the due date has an overdue day,
        # and without grace it isn't forgiven.
        if loan["returned"] and grace == 0 and end > due and overdue < 1:
            return f"loan {i}: returned after the due date but not overdue"
        # Kind 1 (bound): the same for an item still out, if today is an open day.
        if not loan["returned"] and grace == 0 and end > due and calendar.is_open(end) and overdue < 1:
            return f"loan {i}: out after the due date but not overdue"
        if loan["returned"] and overdue:
            late.setdefault(loan["member"], []).append((end, overdue))

    # Kind 1 (no repeats): one entry for each member.
    until = {row["member"]: _number(row["until"]) for row in output["suspended"]}
    if len(until) != len(output["suspended"]):
        return "a member is in suspended twice"
    # Kind 1 (order): the latest `until` first, the same `until` in alphabetical order.
    keys = [(-_number(row["until"]), row["member"]) for row in output["suspended"]]
    if keys != sorted(keys):
        return "suspended is in the wrong order"
    # Kind 1 (names that occur in the input): only a member who returned something can be suspended.
    if not set(until) <= {loan["member"] for loan in data["loans"] if loan["returned"]}:
        return "suspended has a member who returned nothing"
    # Kind 1 (fact inside the output): only overdue days of a returned item suspend a member.
    if not set(until) <= set(late):
        return "a member without overdue days on a returned item is suspended"
    for member, items in late.items():
        # Kind 2 (total): every overdue day of a returned item is a suspension day of its member, no two on the same day,
        # and all of them after the first return.
        if until.get(member, 0) < min(end for end, _ in items) + sum(days for _, days in items):
            return f"{member}: the suspension has fewer days than the overdue days"
        # Kind 1 (bound): the suspension for an item lies wholly after its return.
        if until[member] < max(end + days for end, days in items):
            return f"{member}: the suspension ends too early for one item"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    makers = [("one more request", _more_requests), ("more loans", _more_loans), ("one day opened or closed", _toggle),
              rng.choice([("same answer", _same), ("other grace", _grace), ("later today", _later)])]
    rng.shuffle(makers)
    made = []
    for name, make in makers:
        changed = make(copy.deepcopy(data), rng)
        if changed is not None:
            made.append((name, changed))
    return made


def _possible_requests(loan, today):
    """The days on which a request for this loan may be made."""
    end = _number(loan["returned"]) if loan["returned"] else today + 1
    return range(_number(loan["borrowed"]) + 1, end)


def _more_requests(data, rng):
    """Each loan gets a request later than those it has, where one is possible."""
    calendar, today, added = _Calendar(data), _number(data["today"]), False
    for loan in data["loans"]:
        kind, asked = data["kinds"][loan["kind"]], [_number(day) for day in loan["requests"]]
        start = max(asked, default=_number(loan["borrowed"])) + 1
        possible = [day for day in _possible_requests(loan, today) if day >= start]
        if not possible or len(asked) >= 10:
            continue
        ends = [_number(loan["borrowed"]) + kind["days"] - 1] + [day + kind["renewal_days"] - 1 for day in asked]
        near = {day for end in ends for day in (end - 1, end, end + 1, calendar.next_open(end), calendar.next_open(end) + 1)}
        if loan["reserved"]:
            near |= {_number(loan["reserved"]), _number(loan["reserved"]) + 1}
        near = sorted(near.intersection(possible))
        day = rng.choice(near) if near and rng.random() < 0.7 else rng.choice(possible[:rng.choice((5, 20, 400))])
        loan["requests"].append(_text(day))
        rng.shuffle(loan["requests"])
        added = True
    return data if added else None


def _more_loans(data, rng):
    """Copies of loans, returned by another or the same member after all that this member returned before."""
    calendar, today, loans = _Calendar(data), _number(data["today"]), data["loans"]
    returns, old = {}, list(loans)
    for loan in old:
        returns.setdefault(loan["member"], 0)
        if loan["returned"]:
            returns[loan["member"]] = max(returns[loan["member"]], _number(loan["returned"]))
    fresh = rng.choice([name for name in ("ab", "new", "zoe", "m") + tuple("x" * n for n in range(1, 13))] * 4)
    names = sorted(returns)
    names = rng.sample(names, min(len(names), 3))
    if fresh not in returns:
        names.insert(0, fresh)
    added = False
    for member in names:
        if len(loans) >= 60:
            break
        for loan in rng.sample(old, min(len(old), 6)):
            first = max([returns.get(member, 0), _number(loan["borrowed"]), *(_number(day) + 1 for day in loan["requests"])])
            if loan["returned"]:
                first = max(first, _number(loan["returned"]))
            if first > today:
                continue
            days = range(first, today + 1)
            shut = [day for day in days if not calendar.is_open(day)]
            pick = rng.random()
            if shut and pick < 0.4:
                day = rng.choice(shut[:6])
            elif pick < 0.8:
                day = rng.choice(days[:10])
            else:
                day = rng.choice(days)
            loans.insert(rng.randint(0, len(loans)),
                         dict(loan, member=member, requests=list(loan["requests"]), returned=_text(day)))
            added = True
            break
    return data if added else None


def _toggle(data, rng):
    """One day changes from open to closed or from closed to open: the last day of a loan or renewal period."""
    calendar, (low, high) = _Calendar(data), _room(data)
    first_periods, others = set(), set()
    for loan in data["loans"]:
        kind = data["kinds"][loan["kind"]]
        first_periods.add(_number(loan["borrowed"]) + kind["days"] - 1)
        others |= {_number(day) + kind["renewal_days"] - 1 for day in loan["requests"]}
        if loan["returned"]:
            others.add(_number(loan["returned"]))
    groups = [sorted(day for day in group if low <= day <= high) for group in (first_periods, others)]
    group = groups[0] if groups[0] and (not groups[1] or rng.random() < 0.7) else groups[1]
    if not group:
        return None
    day = rng.choice(group)
    text, normally_open = _text(day), (day - 1) % 7 + 1 not in calendar.weekdays
    was_open = calendar.is_open(day)
    here, there = ("open_dates", "closed_dates") if was_open else ("closed_dates", "open_dates")
    if text in data[here]:
        data[here].remove(text)
    if normally_open == was_open:
        if len(data[there]) >= 40:
            return None
        data[there].insert(rng.randint(0, len(data[there])), text)
    return data


def _grace(data, rng):
    """Another number of forgiven days."""
    old = data["grace"]
    data["grace"] = rng.choice([n for n in (0, 0, 0, old - 1, old + 1, old + 1, old + 3) if 0 <= n <= 10 and n != old])
    return data


def _later(data, rng):
    """The report is made on a later day."""
    today = _number(data["today"])
    day = min(today + rng.choice((1, 1, 2, 3, 7, 12)), _room(data)[1])
    data["today"] = _text(day)
    return data if day > today else None


def _same(data, rng):
    """Many edits, none of which has an effect. The loans are put in the opposite order and all dates may be shifted."""
    calendar, today = _Calendar(data), _number(data["today"])
    for loan in data["loans"]:
        asked = [_number(day) for day in loan["requests"]]
        reserved = _number(loan["reserved"]) if loan["reserved"] else None
        if reserved is None or reserved >= max(asked, default=0):
            # A reservation stands in the way only of requests on later days.
            if rng.random() < 0.7:
                reserved = rng.choice((None, max(asked, default=_number(loan["borrowed"]))))
        else:
            # A request on a later day than the reservation is refused, and a refused request changes nothing.
            if rng.random() < 0.5:
                asked = [day for day in asked if day <= reserved]
            free = [day for day in _possible_requests(loan, today) if day > reserved and day not in asked]
            asked += rng.sample(free, min(len(free), 10 - len(asked), rng.randint(0, 2)))
        if loan["returned"]:
            # An item returned on a closed day is checked in on the next open day, as if it had been returned then.
            check_in = first = calendar.next_open(_number(loan["returned"]))
            while not calendar.is_open(first - 1):
                first -= 1
            low = max([first, _number(loan["borrowed"]), *(day + 1 for day in asked)])
            days = range(low, min(check_in, today) + 1)
            if days:
                loan["returned"] = _text(rng.choice(days))
        rng.shuffle(asked)
        loan["requests"] = [_text(day) for day in asked]
        loan["reserved"] = None if reserved is None else _text(reserved)
    # A closed date on a closed weekday and an open date on an open weekday change no day.
    low, high = _room(data)
    listed = calendar.closed | calendar.opened
    for _ in range(3):
        day = rng.randint(max(low, today - 60), min(high, today + 20))
        key = "closed_dates" if (day - 1) % 7 + 1 in calendar.weekdays else "open_dates"
        if day not in listed and len(data[key]) < 40:
            data[key].append(_text(day))
            listed.add(day)
    # A kind that no loan has plays no part.
    if len(data["kinds"]) < 6 and "unused" not in data["kinds"]:
        data["kinds"]["unused"] = {"days": 4, "renewal_days": 9, "max_renewals": 3}
    # All lists of dates and weekdays are in no particular order.
    for key in ("closed_dates", "open_dates", "closed_weekdays"):
        rng.shuffle(data[key])
    data["loans"].reverse()
    # Only the distance between days and their weekdays matter.
    days = _all_days(data)
    step = min(max(rng.choice((0, 0, 1, -1, 3, 7, -30, 365)), FIRST - min(days)), LAST - max(days))
    data["today"] = _text(today + step)
    data["closed_weekdays"] = [(day - 1 + step) % 7 + 1 for day in data["closed_weekdays"]]
    for key in ("closed_dates", "open_dates"):
        data[key] = [_text(_number(day) + step) for day in data[key]]
    for loan in data["loans"]:
        loan["requests"] = [_text(_number(day) + step) for day in loan["requests"]]
        for key in ("borrowed", "reserved", "returned"):
            loan[key] = _text(_number(loan[key]) + step) if loan[key] else None
    return data


# ---------------------------------------------------------------- two outputs

def compare(name, data, output, changed, changed_output):
    return {"one more request": _compare_requests, "more loans": _compare_loans, "one day opened or closed": _compare_toggle,
            "same answer": _compare_same, "other grace": _compare_grace,
            "later today": _compare_later}[name](data, output, changed, changed_output)


def _until(output):
    return {row["member"]: _number(row["until"]) for row in output["suspended"]}


def _others_changed(before, after, touched):
    """Kind 3: a member's suspensions depend only on the check-ins and overdue days of the member's own returned items."""
    before, after = _until(before), _until(after)
    for member in sorted(set(before) | set(after)):
        if member not in touched and before.get(member) != after.get(member):
            return f"{member}: the suspension changed, though nothing changed for this member"
    return None


def _bad_overdue(old, difference, grace, new_grace, new):
    """Kind 3: whether `new` can't follow from `old` when the overdue days before forgiving change by `difference`.

    If `old` was 0, up to `grace` days may have been forgiven, so only a bound is known.
    """
    if old:
        days = max(0, old + difference)
        return new != (days if days > new_grace else 0)
    return new > max(0, grace + difference)


def _compare_requests(data, output, changed, changed_output):
    calendar, grace, touched = _Calendar(data), data["grace"], set()
    for i, (loan, longer) in enumerate(zip(data["loans"], changed["loans"])):
        before, after = output["loans"][i], changed_output["loans"][i]
        new = set(longer["requests"]) - set(loan["requests"])
        if before != after:
            touched.add(loan["member"])
        if not new:
            # Kind 3 (nothing added to this loan): each loan stands on its own.
            if before != after:
                return f"loan {i}: changed though it got no request"
            continue
        day, kind, due = _number(new.pop()), data["kinds"][loan["kind"]], _number(before["due"])
        refused = (day > due or before["renewals"] >= kind["max_renewals"]
                   or (loan["reserved"] is not None and _number(loan["reserved"]) < day))
        if refused:
            # Kind 3 (request added after all others): "A refused request changes nothing".
            if before != after:
                return f"loan {i}: a refused request changed the loan"
            continue
        # Kind 3 (request added after all others): a granted request is one more renewal, also if the due date stays.
        if after["renewals"] != before["renewals"] + 1:
            return f"loan {i}: one more granted request is not one more renewal"
        # Kind 3 (request added after all others): the due date becomes the end of the new period, moved to an open day,
        # unless the loan had a later one.
        if _number(after["due"]) != max(due, calendar.next_open(day + kind["renewal_days"] - 1)):
            return f"loan {i}: the added renewal gives another due date"
        # Kind 3 (due date moved): the open days up to the new due date are no longer overdue days.
        if _bad_overdue(before["overdue"], -calendar.count(due, _number(after["due"])), grace, grace, after["overdue"]):
            return f"loan {i}: the overdue days don't fit the later due date"
    return _others_changed(output, changed_output, touched)


def _compare_loans(data, output, changed, changed_output):
    calendar, today, grace = _Calendar(data), _number(data["today"]), data["grace"]
    before, after, i, touched = _until(output), _until(changed_output), 0, set()
    for loan, row in zip(changed["loans"], changed_output["loans"]):
        if i < len(data["loans"]) and loan == data["loans"][i]:
            # Kind 3 (loans added): each loan stands on its own, so the others keep their entries and order.
            if row != output["loans"][i]:
                return f"loan {i}: changed by adding other loans"
            i += 1
            continue
        member, check_in = loan["member"], calendar.next_open(_number(loan["returned"]))
        touched.add(member)
        for model, old in zip(data["loans"], output["loans"]):
            if any(model[key] != loan[key] for key in ("kind", "borrowed", "requests", "reserved")):
                continue
            # Kind 3 (a copy with a later return): the return plays no part in the due date and the renewals.
            if (row["due"], row["renewals"]) != (old["due"], old["renewals"]):
                return "a copy of a loan has another due date or number of renewals"
            # Kind 3 (a copy with a later return): overdue days are counted up to and including check-in or today, so
            # the open days between the two ends are the difference.
            end = calendar.next_open(_number(model["returned"])) if model["returned"] else today
            difference = calendar.count(end, check_in) - calendar.count(check_in, end)
            if _bad_overdue(old["overdue"], difference, grace, grace, row["overdue"]):
                return "the overdue days of a copy don't fit its later return"
        # Kind 3 (an item added that the member returns last): it adds a suspension of as many days as it has overdue
        # days, from the day after check-in or after the end of the suspension that is still running.
        expected = before.get(member)
        if row["overdue"]:
            expected = max(before.get(member, 0), check_in) + row["overdue"]
        if after.get(member) != expected:
            return f"{member}: the suspension doesn't fit the added loan"
    return _others_changed(output, changed_output, touched)


def _compare_toggle(data, output, changed, changed_output):
    old, new, today, grace = _Calendar(data), _Calendar(changed), _number(data["today"]), data["grace"]
    day = next(day for day in (old.closed ^ new.closed) | (old.opened ^ new.opened) if old.is_open(day) != new.is_open(day))
    closing, touched = old.is_open(day), set()
    for i, loan in enumerate(data["loans"]):
        before, after = output["loans"][i], changed_output["loans"][i]
        due, new_due = _number(before["due"]), _number(after["due"])
        end = new_end = today
        if loan["returned"]:
            end, new_end = (calendar.next_open(_number(loan["returned"])) for calendar in (old, new))
        if before != after or end != new_end:
            touched.add(loan["member"])
        if any(_number(request) > day for request in loan["requests"]):
            continue
        # Kind 3 (a day opened or closed): a due date moves only between this day and the next open day after it, so the
        # answer to a request made no later than this day stays the same.
        if after["renewals"] != before["renewals"]:
            return f"loan {i}: opening or closing a later day changed the renewals"
        # Kind 3 (a day closed): what was due on this day is due on the next open day, and nothing else moves.
        if closing and new_due != (new.next_open(day) if due == day else due):
            return f"loan {i}: the due date doesn't fit the closed day"
        # Kind 3 (a day opened): a due date stays or moves back to this day.
        if not closing and new_due != due and not (new_due == day and due == old.next_open(day)):
            return f"loan {i}: the due date doesn't fit the opened day"
        # Kind 3 (the last day of the loan period opened or closed): an item is due on that day only while it is open, so
        # the due date of a loan without renewals moves.
        last = _number(loan["borrowed"]) + data["kinds"][loan["kind"]]["days"] - 1
        if before["renewals"] == 0 and last == day and due == new_due:
            return f"loan {i}: the due date stayed when the last day of the period was opened or closed"
        # Kind 3 (a day opened or closed): only open days are overdue days, so between the due date and the return or today
        # this day is one overdue day more or less. On or after the day of return, the day of check-in takes its place.
        stop = _number(loan["returned"]) if loan["returned"] else today + 1
        difference = (-1 if closing else 1) if min(due, new_due) <= day < stop else 0
        if _bad_overdue(before["overdue"], difference, grace, grace, after["overdue"]):
            return f"loan {i}: the overdue days don't fit the opened or closed day"
    return _others_changed(output, changed_output, touched)


def _compare_grace(data, output, changed, changed_output):
    touched = set()
    for i, (loan, before, after) in enumerate(zip(data["loans"], output["loans"], changed_output["loans"])):
        if before != after:
            touched.add(loan["member"])
        # Kind 3 (another grace): grace plays no part in the due date and the renewals.
        if (before["due"], before["renewals"]) != (after["due"], after["renewals"]):
            return f"loan {i}: grace changed the due date or the renewals"
        # Kind 3 (another grace): all overdue days are forgiven or none.
        if _bad_overdue(before["overdue"], 0, data["grace"], changed["grace"], after["overdue"]):
            return f"loan {i}: the overdue days don't fit the other grace"
    return _others_changed(output, changed_output, touched)


def _compare_later(data, output, changed, changed_output):
    grace, more = data["grace"], _Calendar(data).count(_number(data["today"]), _number(changed["today"]))
    for i, (loan, before, after) in enumerate(zip(data["loans"], output["loans"], changed_output["loans"])):
        # Kind 3 (a later today): today plays no part in the due date, the renewals and items that are back.
        if (before["due"], before["renewals"]) != (after["due"], after["renewals"]) or (loan["returned"] and before != after):
            return f"loan {i}: a later today changed more than the overdue days of an item still out"
        # Kind 3 (a later today): for an item still out, each open day up to the new today is one more overdue day.
        if not loan["returned"] and _bad_overdue(before["overdue"], more, grace, grace, after["overdue"]):
            return f"loan {i}: the overdue days don't fit the later today"
    # Kind 3 (a later today): "Items that are still out cause no suspension", and the others are listed whether or not
    # their suspension has begun or is over.
    return _others_changed(output, changed_output, set())


def _compare_same(data, output, changed, changed_output):
    # Kind 3 (edits without effect, all dates shifted, loans in the opposite order): the same answer, shifted and reversed.
    step = _number(changed["today"]) - _number(data["today"])
    expected = [dict(row, due=_text(_number(row["due"]) + step)) for row in reversed(output["loans"])]
    if changed_output["loans"] != expected:
        return "loans changed by edits that have no effect"
    if _until(changed_output) != {member: until + step for member, until in _until(output).items()}:
        return "suspended changed by edits that have no effect"
    return None
