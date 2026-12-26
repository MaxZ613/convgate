"""Properties of right answers for library_loans. Kinds: 1 facts and bounds, 2 totals, 3 effects of a known change."""
import random
from datetime import date, timedelta

DAY = timedelta(days=1)
FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)
ADDED, FLIPPED = "loans added", "days opened or closed"


def _d(text):
    return date.fromisoformat(text)


def _is_open(data, day):
    text = day.isoformat()
    return text in data["open_dates"] or (
        text not in data["closed_dates"] and day.isoweekday() not in data["closed_weekdays"])


def _period_end(data, loan):
    return _d(loan["borrowed"]) + (data["kinds"][loan["kind"]]["days"] - 1) * DAY


def _is_day(value):
    return type(value) is str and len(value) == 10 and _d(value).isoformat() == value


# ---------------------------------------------------------------- one output

def check(data, output):
    # Kind 1, "Output": exactly the keys shown, one row per loan, numbers are integers, days are dates.
    if type(output) is not dict or set(output) != {"loans", "suspended"}:
        return "not an object with the keys loans and suspended"
    rows, suspended = output["loans"], output["suspended"]
    if type(rows) is not list or len(rows) != len(data["loans"]) or type(suspended) is not list:
        return "loans or suspended is not a list of the right length"
    for row in rows:
        if type(row) is not dict or set(row) != {"due", "renewals", "overdue"} or not _is_day(row["due"]):
            return "a loan's row has the wrong shape"
        if type(row["renewals"]) is not int or type(row["overdue"]) is not int:
            return "renewals and overdue must be integers"
    for entry in suspended:
        if type(entry) is not dict or set(entry) != {"member", "until"} or not _is_day(entry["until"]):
            return "a suspension has the wrong shape"

    late = {}
    for i, (loan, row) in enumerate(zip(data["loans"], rows)):
        due, end = _d(row["due"]), _d(loan["returned"] or data["today"])
        # Kind 1, "Due date" and "Renewals": an item is always due on an open day.
        if not _is_open(data, due):
            return f"loan {i}: due on a closed day"
        # Kind 1, "Due date" and "Renewals": never due before the last day of the loan period (lower bound).
        if due < _period_end(data, loan):
            return f"loan {i}: due before the loan period ends"
        # Kind 1, "Renewals": no more renewals than max_renewals or than requests (bounds).
        if not 0 <= row["renewals"] <= min(len(loan["requests"]), data["kinds"][loan["kind"]]["max_renewals"]):
            return f"loan {i}: impossible number of renewals"
        # Kind 1, "Overdue days": up to `grace` overdue days are given as 0.
        if row["overdue"] < 0 or 0 < row["overdue"] <= data["grace"]:
            return f"loan {i}: overdue days that are forgiven"
        # Kind 1, "Overdue days": no more than the calendar days from the due date to the return or today (upper bound).
        if row["overdue"] > max(0, (end - due).days):
            return f"loan {i}: more overdue days than days"
        if loan["returned"] and row["overdue"]:
            late.setdefault(loan["member"], []).append((end, row["overdue"]))

    # Kind 1, "Output": one entry per member, the latest `until` first, then alphabetical order.
    order = [(-_d(entry["until"]).toordinal(), entry["member"]) for entry in suspended]
    until = _until(output)
    if order != sorted(order) or len(until) != len(suspended):
        return "suspended is out of order or has a member twice"
    # Kind 1, "Suspensions": a suspended member has brought back an item with overdue days.
    if not set(until) <= set(late):
        return "suspended without a late return"
    for member, returns in late.items():
        # Kind 1, "Output": a member with a late return is listed, also if the suspension is over.
        if member not in until:
            return f"{member} is not in suspended"
        # Kind 1, "Suspensions": a suspension begins after the return and lasts the loan's overdue days (lower bound).
        if any(until[member] < day + days * DAY for day, days in returns):
            return f"{member}: suspended for too short a time"
        # Kind 2, "Suspensions": the suspensions of a member follow each other, so their days add up (lower bound).
        if until[member] < min(returns)[0] + sum(days for _, days in returns) * DAY:
            return f"{member}: the suspensions overlap"
    return None


def _until(output):
    return {entry["member"]: _d(entry["until"]) for entry in output["suspended"]}


# ---------------------------------------------------------------- changes

def changes(data, rng):
    seed = rng.randrange(10 ** 9)
    result = [(f"{ADDED} {seed}", _add_loans(data, seed)[0])]
    flipped = _flip_days(data, rng)
    return result + ([(FLIPPED, flipped)] if flipped else [])


def compare(name, data, output, changed, changed_output):
    if name == FLIPPED:
        return _compare_flipped(data, output, changed, changed_output)
    relations = _add_loans(data, int(name.rsplit(" ", 1)[1]))[1]
    rows, new = output["loans"], changed_output["loans"]
    # Kind 3, "Input" and "Output": lists have no order, a date that repeats what its weekday says has no effect, and a
    # loan has no effect on another loan's row.
    if new[:len(rows)] != rows[::-1]:
        return "the rows of the old loans changed"
    # Kind 3, "Suspensions": loans of other members, and items still out, have no effect on a member's suspension.
    before, after = _until(output), _until(changed_output)
    members = {loan["member"] for loan in data["loans"]}
    if before != {member: day for member, day in after.items() if member in members}:
        return "the suspensions of the old members changed"
    for relation, *places in relations:
        if reason := relation(changed, new, after, *places):
            return reason
    return None


def _spot(data):
    """The earliest day that may be used, so that all dates stay within 400 days."""
    dates = [data["today"], *data["closed_dates"], *data["open_dates"]]
    for loan in data["loans"]:
        dates += [loan["borrowed"], *loan["requests"], *(loan[k] for k in ("reserved", "returned") if loan[k])]
    return _d(min(dates)), _d(max(dates))


def _add_loans(data, seed):
    """The changed input, and the relations (function, places of the loans it is about) that must hold in its output."""
    rng = random.Random(seed)
    today = _d(data["today"])
    low, high = _spot(data)
    lowest = max(FIRST, high - 400 * DAY)
    loans = [dict(loan, requests=loan["requests"][::-1]) for loan in data["loans"][::-1]]
    old = len(loans)
    changed = dict(data, loans=loans, closed_weekdays=data["closed_weekdays"][::-1],
                   closed_dates=data["closed_dates"][::-1], open_dates=data["open_dates"][::-1])
    for _ in range(3):
        day = low + rng.randint(0, (high - low).days) * DAY
        text, key = day.isoformat(), "closed_dates" if day.isoweekday() in data["closed_weekdays"] else "open_dates"
        if text not in changed["closed_dates"] + changed["open_dates"] and len(changed[key]) < 40:
            changed[key].append(text)

    used, relations = {loan["member"] for loan in loans}, []

    def newcomer():
        while True:
            name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(4))
            if name not in used:
                used.add(name)
                return name

    def add(group, *found):
        """Adds the loans if there is room. `found` are relations whose places are old ones or loans of the group."""
        if len(loans) + len(group) > 60:
            return
        places = {id(loan): len(loans) + i for i, loan in enumerate(group)}
        loans.extend(group)
        for relation, *about in found:
            relations.append((relation, *(places.get(id(x), x) if isinstance(x, dict) else x for x in about)))

    def member_group(member):
        back = [loan for loan in loans[:old] if loan["member"] == member and loan["returned"]]
        if not back:
            return
        rng.shuffle(back)
        final = max(back, key=lambda loan: loan["returned"])
        alone, twice, others = newcomer(), newcomer(), newcomer()
        single = dict(final, member=alone)
        pair = [dict(final, member=twice), dict(final, member=twice)]
        add([single, *pair], (_first_suspension, single), (_second_suspension, single, pair[0]))
        if len(back) > 1 and single in loans:
            rest = [dict(loan, member=others) for loan in back if loan is not final]
            add(rest, (_last_return, loans.index(single), member, others))

    def later_borrowing(i):
        base = loans[i]
        group = []
        if base["requests"]:
            base = dict(base, requests=[], returned=None)
            group.append(base)
        day = _d(base["borrowed"]) + rng.choice((1, 1, 1, 2, 3)) * DAY
        if day <= today:
            moved = dict(base, borrowed=day.isoformat(), requests=[], reserved=None, returned=None)
            add([*group, moved], (_borrowed_later, base if group else i, moved))

    def request(i):
        base = loans[i]
        kind = data["kinds"][base["kind"]]
        asked = sorted(base["requests"])
        group, place = [], i
        if asked and rng.random() < 0.5:
            cut = rng.randrange(len(asked))
            q = _d(asked[cut])
            place = base = dict(base, requests=asked[:cut], returned=None)
            group.append(base)
            more = dict(base, requests=asked[:cut + 1][::-1])
        else:
            if len(asked) >= 10:
                return
            last = _d(asked[-1]) if asked else _d(base["borrowed"])
            end = _period_end(data, base)
            if asked:
                end = max(end, last + (kind["renewal_days"] - 1) * DAY)
            about = [end, end, end + DAY, end + DAY, end + 2 * DAY, end + 3 * DAY, end - DAY, last + DAY,
                     end - (kind["renewal_days"] - 1) * DAY, _period_end(data, base) + DAY]
            about = [day for day in about if last < day <= today]
            if not about:
                return
            q = rng.choice(about)
            more = dict(base, requests=[q.isoformat(), *asked], returned=None)
            if base["reserved"] is None or not asked or base["reserved"] >= asked[-1]:
                choice = rng.random()
                if choice < 0.5:
                    more["reserved"] = None
                elif choice < 0.8:
                    more["reserved"] = q.isoformat()
                else:
                    more["reserved"] = (q - DAY).isoformat()
        group.append(more)
        start, same_end = q + (kind["renewal_days"] - kind["days"]) * DAY, None
        if lowest <= start <= today:
            same_end = dict(base, borrowed=start.isoformat(), requests=[], reserved=None, returned=None)
            group.append(same_end)
        add(group, (_one_more_request, place, more, q, same_end))

    def later_return(i):
        base = loans[i]
        if base["returned"] is None and data["today"] not in base["requests"] and rng.random() < 0.6:
            back = dict(base, member=newcomer(), returned=data["today"])
            add([back], (_returned_today, i, back))
            return
        last = max([_d(base["borrowed"]) - DAY, *map(_d, base["requests"])])
        end = _period_end(data, base)
        if base["requests"]:
            end = max(end, last + (data["kinds"][base["kind"]]["renewal_days"] - 1) * DAY)
        about = [end, end + DAY, *(end + (data["grace"] + n) * DAY for n in range(1, 8))]
        about += [day - DAY for day in about if not _is_open(data, day)]
        if base["returned"]:
            about += 3 * [_d(base["returned"])]
        about = [day for day in about if last < day < today]
        if about:
            day = rng.choice(about)
            one = dict(base, member=newcomer(), returned=day.isoformat())
            two = dict(base, member=newcomer(), returned=(day + DAY).isoformat())
            add([one, two], (_same_loan, i, one), (_first_suspension, one), (_returned_a_day_later, one, two))

    members = sorted(used)
    rng.shuffle(members)
    for member in members[:3]:
        member_group(member)
    groups = [(make, i) for make in (later_borrowing, request, request, later_return) for i in range(old)]
    rng.shuffle(groups)
    for make, i in groups:
        make(i)
    return changed, relations


# ---------------------------------------------------------------- what added loans must give

def _same_loan(data, rows, until, old, new):
    # Kind 3, "Due date" and "Renewals": the day of return has no effect on the due date or the renewals.
    if (rows[old]["due"], rows[old]["renewals"]) != (rows[new]["due"], rows[new]["renewals"]):
        return "another day of return changes the due date or the renewals"


def _borrowed_later(data, rows, until, old, new):
    # Kind 3, "Due date": if the loan is borrowed some days later, its period ends as many days later. While that is not
    # after the old due date, only closed days were skipped and the due date stays; otherwise it is later.
    before, after = _d(rows[old]["due"]), _d(rows[new]["due"])
    stays = _period_end(data, data["loans"][new]) <= before
    if stays and after != before or not stays and after <= before:
        return "wrong due date for the same loan borrowed later"


def _one_more_request(data, rows, until, old, new, day, same_end):
    # Kind 3, "Renewals": one request is added after all others. If it is refused nothing changes.
    # If it is granted there is one renewal more, and the due date is the old one or, if later, the one that belongs to the
    # end of the renewal period; a loan whose own period ends on that same day has that due date.
    loan, before, after = data["loans"][new], rows[old], rows[new]
    kind, due = data["kinds"][loan["kind"]], _d(before["due"])
    refused = (day > due or before["renewals"] >= kind["max_renewals"]
               or loan["reserved"] is not None and _d(loan["reserved"]) < day)
    if refused:
        if (after["due"], after["renewals"]) != (before["due"], before["renewals"]):
            return "a refused request changes the loan"
        return None
    if after["renewals"] != before["renewals"] + 1:
        return "a granted request is not counted"
    end = day + (kind["renewal_days"] - 1) * DAY
    if end <= due and after["due"] != before["due"]:
        return "a renewal that ends before the due date changes it"
    if _d(after["due"]) < max(due, end):
        return "due before the renewal period ends"
    if same_end is not None and _d(after["due"]) != max(due, _d(rows[same_end]["due"])):
        return "a renewal period and a loan period with the same last day give different due dates"


def _returned_today(data, rows, until, old, new):
    # Kind 3, "Overdue days": an item that is out is now returned today. If today is an open day it is the day of check-in
    # and the overdue days stay; if not, the day of check-in is one more open day.
    if reason := _same_loan(data, rows, until, old, new):
        return reason
    today = _d(data["today"])
    more = int(today > _d(rows[new]["due"]) and not _is_open(data, today))
    return _more_days(data["grace"], rows[old]["overdue"], rows[new]["overdue"], more)


def _returned_a_day_later(data, rows, until, old, new):
    # Kind 3, "Overdue days": the item is returned a day later. If it was returned on a closed day the check-in stays;
    # if on an open day, the check-in moves to the next open day, which is one more overdue day.
    if reason := _same_loan(data, rows, until, old, new):
        return reason
    first, due = _d(data["loans"][old]["returned"]), _d(rows[old]["due"])
    was_open = _is_open(data, first)
    a, b = rows[old]["overdue"], rows[new]["overdue"]
    if reason := _more_days(data["grace"], a, b, int(first >= due and was_open)):
        return reason
    if first == due and b != (1 if data["grace"] == 0 else 0):
        return "returned the day after the due date, that is one overdue day"
    # Kind 3, "Suspensions": with the same check-in the suspension stays; if check-in and overdue days both grow by one,
    # it ends two days later.
    one, two = until.get(data["loans"][old]["member"]), until.get(data["loans"][new]["member"])
    if a and b and one and two:
        if not was_open and one != two:
            return "the same check-in gives another suspension"
        if was_open and _is_open(data, first + DAY) and two != one + 2 * DAY:
            return "a check-in one day later does not move the suspension as it should"


def _more_days(grace, before, after, more):
    # Kind 3, "Overdue days": `more` overdue days are added (or taken away). What was forgiven stays forgiven unless days
    # are added, and then it is at most `more` above the grace limit.
    if before:
        if after != (before + more if before + more > grace else 0):
            return "the overdue days do not change with the open days"
    elif after > (grace + more if more > 0 else 0):
        return "forgiven overdue days come back"


def _first_suspension(data, rows, until, new):
    # Kind 3, "Suspensions": a new member with one late return is added. The suspension begins the day after check-in and
    # lasts as many calendar days as the loan has overdue days.
    loan, days = data["loans"][new], rows[new]["overdue"]
    day = _d(loan["returned"])
    if days and _is_open(data, day) and until.get(loan["member"]) != day + days * DAY:
        return "wrong end of a member's only suspension"


def _second_suspension(data, rows, until, single, double):
    # Kind 3, "Suspensions": the same late return a second time. The second suspension begins after the first one ends.
    one, two = until.get(data["loans"][single]["member"]), until.get(data["loans"][double]["member"])
    if (one and one + rows[single]["overdue"] * DAY) != two:
        return "a second suspension does not follow the first"


def _last_return(data, rows, until, single, member, others):
    # Kind 3, "Suspensions": the last return is added to a member's other returns. Its suspension follows the earlier ones if
    # they are still running, and otherwise is as if it were the only one. Without overdue days it has no effect.
    days, earlier = rows[single]["overdue"], until.get(others)
    alone = until.get(data["loans"][single]["member"])
    if days == 0 or earlier is None:
        expected = earlier if days == 0 else alone
    else:
        expected = alone and max(alone, earlier + days * DAY)
    if until.get(member) != expected:
        return "the last return does not add to the member's suspensions as it should"


# ---------------------------------------------------------------- open days closed, closed days opened

def _flip_days(data, rng):
    if not data["loans"]:
        return None
    low, high = _spot(data)
    top = min(LAST, low + 400 * DAY)
    low = max(FIRST, high - 400 * DAY)
    ends, between = [], []
    for loan in data["loans"]:
        end, last = _period_end(data, loan), _d(loan["returned"] or data["today"])
        if not loan["requests"]:
            ends.append(end)
        between += [end + n * DAY for n in range(1, (last - end).days)]
    changed = dict(data, closed_dates=list(data["closed_dates"]), open_dates=list(data["open_dates"]))
    shut_ends = [day for day in ends if not _is_open(data, day)]
    shut, opened = ([day for day in between if _is_open(data, day) is state] for state in (False, True))
    picks = [rng.choice(days) for days in (shut_ends, shut, opened) if days and rng.random() < 0.75]
    if not picks:
        picks = [rng.choice(shut_ends or shut or opened or ends or [_d(data["today"])])]
    low_seen, high_seen = _spot(data)
    for day in sorted(set(picks)):
        low_seen, high_seen = min(low_seen, day), max(high_seen, day)
        if low <= day <= top and (high_seen - low_seen).days <= 400:
            _flip(changed, day)
    usual = 7 - len(data["closed_weekdays"])
    if len(changed["closed_dates"]) > 40 or len(changed["open_dates"]) > 40 or not usual:
        return None
    return changed


def _flip(data, day):
    text, state = day.isoformat(), _is_open(data, day)
    for key in ("closed_dates", "open_dates"):
        if text in data[key]:
            data[key].remove(text)
    if _is_open(data, day) is state:
        data["closed_dates" if state else "open_dates"].append(text)


def _compare_flipped(data, output, changed, changed_output):
    days = {_d(t) for d in (data, changed) for key in ("closed_dates", "open_dates") for t in d[key]}
    opened = {day for day in days if _is_open(changed, day) and not _is_open(data, day)}
    closed = {day for day in days if _is_open(data, day) and not _is_open(changed, day)}
    unsure = set()
    for i, (loan, old, new) in enumerate(zip(data["loans"], output["loans"], changed_output["loans"])):
        due, end = _d(old["due"]), _period_end(data, loan)
        if loan["requests"]:
            first = _d(min(loan["requests"])) + (data["kinds"][loan["kind"]]["renewal_days"] - 1) * DAY
            if any(min(first, end) <= day <= due for day in opened | closed):
                unsure.add(loan["member"])
                continue
        else:
            # Kind 3, "Due date": if a day from the last day of the period up to the due date is opened, the item is due then.
            earlier = [day for day in opened if end <= day < due]
            if earlier:
                unsure.add(loan["member"])
                if _d(new["due"]) != min(earlier):
                    return f"loan {i}: not due on the day that was opened"
                continue
            # Kind 3, "Due date": if the due date is closed, the item is due on a later day.
            if due in closed:
                unsure.add(loan["member"])
                if _d(new["due"]) <= due:
                    return f"loan {i}: still due on the day that was closed"
                continue
        # Kind 3, "Due date" and "Renewals": days opened or closed elsewhere have no effect on the due date or the renewals.
        if (new["due"], new["renewals"]) != (old["due"], old["renewals"]):
            return f"loan {i}: a day that does not matter changes the due date or the renewals"
        # Kind 3, "Overdue days": each day opened between the due date and the return (or up to today) is one overdue day
        # more, each day closed one less. The day of check-in is an open day in any case.
        last = _d(loan["returned"]) - DAY if loan["returned"] else _d(data["today"])
        more = sum(due < day <= last for day in opened) - sum(due < day <= last for day in closed)
        if reason := _more_days(data["grace"], old["overdue"], new["overdue"], more):
            return f"loan {i}: {reason}"
        if loan["returned"]:
            back = _d(loan["returned"])
            moved = any(day >= back for day in opened | closed) and not (_is_open(data, back) and _is_open(changed, back))
            if moved or new["overdue"] != old["overdue"]:
                unsure.add(loan["member"])
    # Kind 3, "Suspensions": suspensions are counted in calendar days, so they stay if check-ins and overdue days stay.
    before, after = _until(output), _until(changed_output)
    for member in {loan["member"] for loan in data["loans"]} - unsure:
        if before.get(member) != after.get(member):
            return f"{member}: a day that does not matter changes the suspension"
    return None
