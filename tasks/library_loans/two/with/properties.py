"""What must hold for every right answer. The kinds are those of the brief: 1 fact, 2 total, 3 known effect of a change."""
import copy
from datetime import date, timedelta


def _n(text):
    return date.fromisoformat(text).toordinal()


def _text(n):
    return date.fromordinal(n).isoformat()


def _weekday(n):
    return date.fromordinal(n).isoweekday()


def _is_open(data, n):
    text = _text(n)
    return text in data["open_dates"] or (
        text not in data["closed_dates"] and _weekday(n) not in data["closed_weekdays"])


def _days(data):
    """All dates of the input as numbers."""
    texts = [data["today"], *data["closed_dates"], *data["open_dates"]]
    for loan in data["loans"]:
        texts += [loan["borrowed"], *loan["requests"]]
        texts += [loan[key] for key in ("reserved", "returned") if loan[key]]
    return [_n(text) for text in texts]


def _last_day(data, loan):
    """The last day of the first loan period, open or not."""
    return _n(loan["borrowed"]) + data["kinds"][loan["kind"]]["days"] - 1


def _untils(output):
    return {row["member"]: _n(row["until"]) for row in output["suspended"]}


# --- one output -----------------------------------------------------------------------------------------------------------


def check(data, output):
    return _shape(data, output) or _loan_facts(data, output) or _suspension_facts(data, output)


def _is_date(value):
    try:
        return type(value) is str and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _shape(data, output):
    # Kind 1. Output: the keys, the types, one entry per loan.
    if type(output) is not dict or set(output) != {"loans", "suspended"}:
        return "not an object with the keys loans and suspended"
    if type(output["loans"]) is not list or type(output["suspended"]) is not list:
        return "loans and suspended must be lists"
    if len(output["loans"]) != len(data["loans"]):
        return "not one entry per loan"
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
    return None


def _longest_closure(data):
    """No run of closed days is longer than this; the true longest run is mostly shorter."""
    return 7 * (len(data["closed_dates"]) // (7 - len(data["closed_weekdays"])) + 1) - 1


def _loan_facts(data, output):
    today, closure = _n(data["today"]), _longest_closure(data)
    for i, (loan, row) in enumerate(zip(data["loans"], output["loans"])):
        kind, due = data["kinds"][loan["kind"]], _n(row["due"])
        requests = [_n(day) for day in loan["requests"]]
        # Kind 1. Due date: always an open day.
        if not _is_open(data, due):
            return f"loan {i}: due on a closed day"
        # Kind 1, a bound. Due date and Renewals: never before the last day of the loan period.
        if due < _last_day(data, loan):
            return f"loan {i}: due before the loan period ends"
        # Kind 1, a loose bound. Due date and Renewals: a period's last day, or later by no more than a run of closed days.
        ends = [_last_day(data, loan)]
        if row["renewals"]:
            ends += [day + kind["renewal_days"] - 1 for day in requests]
        if due > max(ends) + closure:
            return f"loan {i}: due long after every period"
        # Kind 1, bounds. Renewals: at most max_renewals, and at most one per request.
        if not 0 <= row["renewals"] <= min(kind["max_renewals"], len(requests)):
            return f"loan {i}: impossible number of renewals"
        # Kind 1, a bound. Renewals: none for a request made after the due date.
        if row["renewals"] > sum(day <= due for day in requests):
            return f"loan {i}: more renewals than requests up to the due date"
        # Kind 1, a bound. Renewals: none for a request made after the day of the reservation.
        if loan["reserved"] and row["renewals"] > sum(day <= _n(loan["reserved"]) for day in requests):
            return f"loan {i}: more renewals than requests up to the reservation"
        # Kind 1, a bound. Overdue days: 0 or more than grace.
        if row["overdue"] < 0 or 0 < row["overdue"] <= data["grace"]:
            return f"loan {i}: overdue days that should be forgiven"
        # Kind 1, a bound. Overdue days: no more than the calendar days after the due date; a closed return day adds one at most.
        most = max(0, (_n(loan["returned"]) if loan["returned"] else today) - due)
        if loan["returned"] and not _is_open(data, _n(loan["returned"])):
            most += 1
        if row["overdue"] > most:
            return f"loan {i}: more overdue days than days since the due date"
    return None


def _suspension_facts(data, output):
    rows = output["suspended"]
    # Kind 1. Output: one entry per member.
    if len({row["member"] for row in rows}) != len(rows):
        return "a member is suspended twice"
    # Kind 1. Output: the latest until first, then alphabetical.
    keys = [(-_n(row["until"]), row["member"]) for row in rows]
    if keys != sorted(keys):
        return "suspended is in the wrong order"
    late = {}
    for loan, row in zip(data["loans"], output["loans"]):
        if loan["returned"] and row["overdue"]:
            late.setdefault(loan["member"], []).append((_n(loan["returned"]), row["overdue"]))
    untils = _untils(output)
    # Kind 1. Suspensions: only members who brought back an item with overdue days.
    for member in untils:
        if member not in late:
            return f"{member} is suspended without a late return"
    for member, items in late.items():
        # Kind 1. Output: every member with a suspension is named.
        if member not in untils:
            return f"{member} has a late return but no suspension"
        # Kind 1, a bound. Suspensions: each lasts its overdue days and begins after the return.
        if any(untils[member] < returned + days for returned, days in items):
            return f"{member}: a suspension is cut short"
        # Kind 2, a bound by a total. Suspensions: they don't overlap, so all their days fit in after the first return.
        total = sum(days for _, days in items)
        if untils[member] < min(items)[0] + total:
            return f"{member}: the suspensions overlap"
        # Kind 2, a loose bound by a total. Suspensions: no more days than the overdue days, after the last check-in.
        if untils[member] > max(items)[0] + _longest_closure(data) + 1 + total:
            return f"{member}: suspended for too long"
    return None


# --- changed inputs -------------------------------------------------------------------------------------------------------


def changes(data, rng):
    makers = [("moved", _moved), ("no effect", _no_effect), ("asked again", _asked_again), ("a day later", _a_day_later),
              rng.choice((("opened", _opened), ("opened", _opened), ("closed", _closed))),
              ("copied", _copied), ("someone else", _someone_else)]
    rng.shuffle(makers)
    made = []
    for name, make in makers:
        if len(made) == 4:
            break
        changed = make(copy.deepcopy(data), rng)
        if changed is not None:
            made.append((name, changed))
    return made


def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


def _same_rows(before, after):
    for i, (old, new) in enumerate(zip(before, after)):
        if old != new:
            return f"loan {i} changed from {old} to {new}"
    return None


# Kind 3, a shift and a new order. Input: lists are in no particular order; all rules speak of days relative to each other and
# of weekdays, which are renumbered along with the shift.
def _moved(data, rng):
    days = _days(data)
    shifts = [n for n in range(-20, 21) if n and min(days) + n >= date(2000, 1, 1).toordinal()
              and max(days) + n <= date(2099, 12, 31).toordinal()]
    n = rng.choice(shifts)

    def move(text):
        return text and _text(_n(text) + n)

    data["today"] = move(data["today"])
    data["closed_weekdays"] = [(day - 1 + n) % 7 + 1 for day in reversed(data["closed_weekdays"])]
    for key in ("closed_dates", "open_dates"):
        data[key] = [move(day) for day in reversed(data[key])]
    data["loans"].reverse()
    for loan in data["loans"]:
        loan["requests"] = [move(day) for day in reversed(loan["requests"])]
        for key in ("borrowed", "reserved", "returned"):
            loan[key] = move(loan[key])
    return data


def _compare_moved(data, output, changed, changed_output):
    n = _n(changed["today"]) - _n(data["today"])
    rows = [{**row, "due": _text(_n(row["due"]) + n)} for row in reversed(output["loans"])]
    if reason := _same_rows(rows, changed_output["loans"]):
        return f"moved by {n} days and reversed: {reason}"
    if {member: day + n for member, day in _untils(output).items()} != _untils(changed_output):
        return f"moved by {n} days and reversed: the suspensions differ"
    return None


# Kind 3, items added that have no effect. Open days: a closed date on a closed weekday, an open date on an open day.
# Renewals: a reservation on or after the day of the last request, a request after the reservation, a request for a kind
# without renewals.
def _no_effect(data, rng):
    days = _days(data)
    named = {*data["closed_dates"], *data["open_dates"]}
    free = [n for n in range(min(days), max(days) + 1) if _text(n) not in named]
    for key, on_closed in (("closed_dates", True), ("open_dates", False)):
        fitting = [n for n in free if (_weekday(n) in data["closed_weekdays"]) == on_closed]
        data[key] += [_text(n) for n in rng.sample(fitting, min(len(fitting), 5, 40 - len(data[key])))]
    today = _n(data["today"])
    for loan in data["loans"]:
        borrowed, asked = _n(loan["borrowed"]), {_n(day) for day in loan["requests"]}
        end = _n(loan["returned"]) if loan["returned"] else today + 1
        if data["kinds"][loan["kind"]]["max_renewals"] == 0:
            refused = range(borrowed + 1, end)
        elif loan["reserved"]:
            refused = range(_n(loan["reserved"]) + 1, end)
        else:
            refused = ()
        last = max(asked, default=borrowed)
        if not loan["reserved"] or _n(loan["reserved"]) >= last:
            loan["reserved"] = _text(last)
            if refused:
                refused = range(max(refused[0], last + 1), end)
        refused = [n for n in refused if n not in asked][:6]
        new = rng.sample(refused, min(len(refused), 2, 10 - len(asked)))
        loan["requests"] = [_text(n) for n in new] + loan["requests"]
    return data


def _compare_no_effect(data, output, changed, changed_output):
    if reason := _same_rows(output["loans"], changed_output["loans"]):
        return f"nothing that matters was added: {reason}"
    if output["suspended"] != changed_output["suspended"]:
        return "nothing that matters was added, but the suspensions differ"
    return None


# Kind 3, a request added after all others of a loan. Renewals: a refused request changes nothing; a granted one is counted,
# and the later of the old due date and the end of the new period applies.
def _asked_again(data, rng):
    today, added = _n(data["today"]), False
    for loan in data["loans"]:
        kind = data["kinds"][loan["kind"]]
        asked = [_n(day) for day in loan["requests"]]
        first = max([_n(loan["borrowed"]), *asked]) + 1
        last = _n(loan["returned"]) - 1 if loan["returned"] else today
        if len(asked) == 10 or first > last:
            continue
        ends = [_last_day(data, loan), *(day + kind["renewal_days"] - 1 for day in asked)]
        near = [end + n for end in ends for n in (0, 0, 1, 2)] + [first, rng.randint(first, last)]
        if loan["reserved"]:
            near += [_n(loan["reserved"]), _n(loan["reserved"]) + 1]
        day = rng.choice([n for n in near if first <= n <= last])
        loan["requests"].insert(0, _text(day))
        added = True
    return data if added else None


def _compare_asked_again(data, output, changed, changed_output):
    for i, (loan, new_loan) in enumerate(zip(data["loans"], changed["loans"])):
        old, new = output["loans"][i], changed_output["loans"][i]
        due, new_due = _n(old["due"]), _n(new["due"])
        if len(loan["requests"]) == len(new_loan["requests"]):
            if old != new:
                return f"loan {i} changed without a new request"
            continue
        kind, day = data["kinds"][loan["kind"]], _n(new_loan["requests"][0])
        # Kind 3. Renewals: the three reasons for refusing; a refused request changes nothing.
        if day > due or old["renewals"] == kind["max_renewals"] or (loan["reserved"] and _n(loan["reserved"]) < day):
            if old != new:
                return f"loan {i}: a refused request changed {old} to {new}"
            continue
        # Kind 3. Renewals: a granted request is counted, also if the due date stays.
        if new["renewals"] != old["renewals"] + 1:
            return f"loan {i}: one more granted request, but {old['renewals']} renewals became {new['renewals']}"
        end = day + kind["renewal_days"] - 1
        # Kind 3. Renewals: the due date never becomes earlier.
        if new_due < max(due, end):
            return f"loan {i}: a renewal made the due date too early"
        # Kind 3. Renewals: a new period that ends no later than the due date leaves it as it was.
        if end <= due and new_due != due:
            return f"loan {i}: a renewal that ends by the due date moved it"
        # Kind 3. Renewals: after a granted request the item is due on the last day of the new period, if that is an open day.
        if end > due and _is_open(data, end) and new_due != end:
            return f"loan {i}: a renewal did not move the due date to the end of its period"
        # Kind 3. Overdue days: counted from the due date, so none are added by a later one.
        if new["overdue"] > old["overdue"] or (new_due == due and new["overdue"] != old["overdue"]):
            return f"loan {i}: a renewal changed the overdue days from {old['overdue']} to {new['overdue']}"
    return _same_untils(data, output, changed_output, lambda loan: True)


def _same_untils(data, output, changed_output, same_check_in):
    # Kind 3. Suspensions: they depend only on the member's check-ins and overdue days, so without a change there they stay.
    touched = {loan["member"] for loan, old, new in zip(data["loans"], output["loans"], changed_output["loans"])
               if loan["returned"] and not (old["overdue"] == new["overdue"] and same_check_in(loan))}
    before, after = _untils(output), _untils(changed_output)
    for member in {loan["member"] for loan in data["loans"]} - touched:
        if before.get(member) != after.get(member):
            return f"{member}: the suspension changed, but no return did"
    return None


def _step_fails(old, new, grace, step):
    """Kind 3. Overdue days: one open day more or less counts as one, subject to grace. Nothing is said about a count that
    grace may hide."""
    if step == 0 or (step < 0 and old == 0):
        return new != old
    if step < 0:
        return new != (old - 1 if old - 1 > grace else 0)
    if old > 0 or grace == 0:
        return new != old + 1
    return new not in (0, grace + 1)


# Kind 3, a shift of today and of every return by one day. Overdue days: one open day more counts as one more; an item
# returned on a closed day is checked in on the same day as before.
def _a_day_later(data, rng):
    days, today = _days(data), _n(data["today"])
    if not data["loans"] or today + 1 - min(days) > 400 or today >= date(2099, 12, 31).toordinal():
        return None
    data["today"] = _text(today + 1)
    for loan in data["loans"]:
        loan["returned"] = loan["returned"] and _text(_n(loan["returned"]) + 1)
    return data


def _compare_a_day_later(data, output, changed, changed_output):
    today, returns = _n(data["today"]), {}
    for i, (loan, old, new) in enumerate(zip(data["loans"], output["loans"], changed_output["loans"])):
        # Kind 3. Renewals: they don't depend on today or on the return.
        if (old["due"], old["renewals"]) != (new["due"], new["renewals"]):
            return f"loan {i}: a later day changed the due date or the renewals"
        due = _n(old["due"])
        if loan["returned"]:
            day = _n(loan["returned"])
            counts = _is_open(data, day)
            returns.setdefault(loan["member"], []).append((day, counts, old["overdue"]))
        else:
            day = today
            counts = _is_open(data, day + 1)
        if _step_fails(old["overdue"], new["overdue"], data["grace"], 1 if counts and day >= due else 0):
            return f"loan {i}: a day later, {old['overdue']} overdue days became {new['overdue']}"
    before, after = _untils(output), _untils(changed_output)
    for member, items in returns.items():
        # Kind 3. Overdue days and Suspensions: the same check-ins give the same suspensions.
        if not any(counts for _, counts, _ in items):
            if before.get(member) != after.get(member):
                return f"{member}: the same check-ins, but another suspension"
        # Kind 3. Suspensions: one return checked in a day later with one overdue day more ends two days later.
        elif len(items) == 1 and items[0][2] and _is_open(data, items[0][0] + 1):
            if after.get(member) != before[member] + 2:
                return f"{member}: returned a day later, but the suspension does not end two days later"
    return None


def _pick_day(data, rng, wanted):
    """A day that is open (or closed) now, preferably one that falls after the loan period of many loans."""
    days, today = _days(data), _n(data["today"])
    fitting = [n for n in range(min(days), max(days) + 1) if _is_open(data, n) == wanted]
    if not fitting:
        return None
    spans = []
    for loan in data["loans"]:
        last = _last_day(data, loan)
        spans.append((last, max(last + 2, _n(loan["returned"]) if loan["returned"] else today)))
    return rng.choices(fitting, [1 + 4 * sum(low <= n <= high for low, high in spans) ** 2 for n in fitting])[0]


# Kind 3, one closed day opened. Open days, Due date and Overdue days.
def _opened(data, rng):
    day = _pick_day(data, rng, False)
    if day is None:
        return None
    text = _text(day)
    if text in data["closed_dates"]:
        data["closed_dates"].remove(text)
    if _weekday(day) in data["closed_weekdays"]:
        if len(data["open_dates"]) == 40:
            return None
        data["open_dates"].append(text)
    return data


# Kind 3, one open day closed. Open days, Due date and Overdue days.
def _closed(data, rng):
    day = _pick_day(data, rng, True)
    if day is None:
        return None
    text = _text(day)
    if text in data["open_dates"]:
        data["open_dates"].remove(text)
    if _weekday(day) not in data["closed_weekdays"]:
        if len(data["closed_dates"]) == 40:
            return None
        data["closed_dates"].append(text)
    return data


def _compare_calendar(data, output, changed, changed_output):
    named = {*data["closed_dates"], *data["open_dates"], *changed["closed_dates"], *changed["open_dates"]}
    day = next(n for n in map(_n, named) if _is_open(data, n) != _is_open(changed, n))
    step = 1 if _is_open(changed, day) else -1
    today = _n(data["today"])
    for i, (loan, old, new) in enumerate(zip(data["loans"], output["loans"], changed_output["loans"])):
        due, new_due = _n(old["due"]), _n(new["due"])
        # Kind 3. Due date: a day after the due date has no part in it, nor in the renewals.
        if day > due and (new_due != due or new["renewals"] != old["renewals"]):
            return f"loan {i}: a day after the due date changed the due date or the renewals"
        # Kind 3. Due date: an item can't stay due on a day that is now closed.
        if day == due and new_due <= due:
            return f"loan {i}: its due date was closed, but it is not due later"
        # Kind 3. Due date and Renewals: opening a day makes no due date later and no renewal possible; closing is the opposite.
        if (new_due - due) * step > 0 or (new["renewals"] - old["renewals"]) * step > 0:
            return f"loan {i}: the due date or the renewals changed in the wrong direction"
        if not loan["requests"] and day < due:
            # Kind 3. Due date: the next open day after the period is now the opened day, or nothing changed.
            if new_due != (day if step > 0 and day >= _last_day(data, loan) else due):
                return f"loan {i}: wrong due date after one day was opened or closed"
        if new_due == due:
            # Kind 3. Overdue days: the open days after the due date, up to check-in or today, are one more or one less. A
            # day from the return on only changes which day is the check-in.
            inside = due < day < _n(loan["returned"]) if loan["returned"] else due < day <= today
            if _step_fails(old["overdue"], new["overdue"], data["grace"], step if inside else 0):
                return f"loan {i}: {old['overdue']} overdue days became {new['overdue']} after one day was opened or closed"
        # Kind 3. Overdue days: an earlier due date and more open days take none away; the opposite adds none.
        elif (new["overdue"] - old["overdue"]) * step < 0:
            return f"loan {i}: the overdue days changed in the wrong direction"

    def same_check_in(loan):
        returned = _n(loan["returned"])
        return day < returned or (day > returned and _is_open(data, returned))

    return _same_untils(data, output, changed_output, same_check_in)


def _last_returns(data):
    """{member: place of the loan that was returned last}"""
    last = {}
    for i, loan in enumerate(data["loans"]):
        if loan["returned"] and (loan["member"] not in last
                                 or loan["returned"] > data["loans"][last[loan["member"]]]["returned"]):
            last[loan["member"]] = i
    return last


# Kind 3, an item added: each member's last return a second time. Suspensions: the second one begins when the first ends.
def _copied(data, rng):
    copies = [copy.deepcopy(data["loans"][i]) for i in _last_returns(data).values()]
    if not copies or len(data["loans"]) + len(copies) > 60:
        return None
    data["loans"] += copies
    return data


def _compare_copied(data, output, changed, changed_output):
    places, count = _last_returns(data), len(data["loans"])
    # Kind 3. Output: every loan is judged by itself, so equal loans have equal entries.
    rows = output["loans"] + [output["loans"][i] for i in places.values()]
    if reason := _same_rows(rows, changed_output["loans"]):
        return f"{len(rows) - count} loans were added twice: {reason}"
    before, after = _untils(output), _untils(changed_output)
    for member, i in places.items():
        # Kind 3. Suspensions: the added one lasts as many calendar days as its loan has overdue days.
        days = output["loans"][i]["overdue"]
        if after.get(member) != (before[member] + days if member in before else None):
            return f"{member}: a second suspension of {days} days did not follow the first"
    return None


# Kind 3, a member's returns but the last given to a new member. Suspensions: members don't affect each other; an earlier
# suspension only matters if it is still running.
def _someone_else(data, rng):
    last, used, new = _last_returns(data), {loan["member"] for loan in data["loans"]}, {}
    for i, loan in enumerate(data["loans"]):
        member = loan["member"]
        if loan["returned"] and last[member] != i:
            if member not in new:
                name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(4))
                while name in used:
                    name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(4))
                used.add(name)
                new[member] = name
            loan["member"] = new[member]
    return data if new else None


def _compare_someone_else(data, output, changed, changed_output):
    # Kind 3. The rules for loans don't mention the member.
    if reason := _same_rows(output["loans"], changed_output["loans"]):
        return f"only members changed: {reason}"
    new = {a["member"]: b["member"] for a, b in zip(data["loans"], changed["loans"]) if a["member"] != b["member"]}
    before, after = _untils(output), _untils(changed_output)
    for member, i in _last_returns(data).items():
        whole, last = before.get(member), after.get(member)
        earlier = after.get(new[member]) if member in new else None
        days, returned = output["loans"][i]["overdue"], _n(data["loans"][i]["returned"])
        if earlier is None or not days:
            # Kind 3. Suspensions: a return without overdue days adds nothing.
            if whole != (last if earlier is None else earlier):
                return f"{member}: a return without overdue days changed the suspension"
        elif earlier <= returned:
            # Kind 3. Suspensions: an earlier one that is over has no effect.
            if whole != last:
                return f"{member}: a suspension that was over changed the next one"
        elif _is_open(data, returned):
            # Kind 3. Suspensions: if an earlier one is still running, the new one begins on the day after it ends.
            if whole != earlier + days:
                return f"{member}: a suspension did not begin when the one before it ended"
        # Kind 3, a bound. Suspensions: the new one begins after check-in and after the earlier one.
        elif whole < max(last, earlier + days):
            return f"{member}: the last suspension begins too early"
    return None


COMPARE = {"moved": _compare_moved, "no effect": _compare_no_effect, "asked again": _compare_asked_again,
           "a day later": _compare_a_day_later, "opened": _compare_calendar, "closed": _compare_calendar,
           "copied": _compare_copied, "someone else": _compare_someone_else}
