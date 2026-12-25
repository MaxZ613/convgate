import re
from datetime import date, datetime, timedelta

_AT_RE = re.compile(
    r'^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(Z|[+-]\d{2}:\d{2})$'
)


def _parse_at_utc_day(at):
    m = _AT_RE.match(at)
    if not m:
        raise ValueError("bad timestamp: %r" % (at,))
    y, mo, d, hh, mi, ss = (int(m.group(i)) for i in range(1, 7))
    tz = m.group(7)
    if tz == 'Z':
        off_min = 0
    else:
        sign = -1 if tz[0] == '-' else 1
        oh = int(tz[1:3])
        om = int(tz[4:6])
        off_min = sign * (oh * 60 + om)
    local = datetime(y, mo, d, hh, mi, ss)
    utc = local - timedelta(minutes=off_min)
    return utc.date()


def solve(data):
    first = date.fromisoformat(data["first_day"])
    last = date.fromisoformat(data["last_day"])

    totals = {}
    d = first
    while d <= last:
        totals[d] = 0
        d += timedelta(days=1)

    for ev in data.get("events", []):
        utc_day = _parse_at_utc_day(ev["at"])
        if utc_day in totals:
            totals[utc_day] += int(ev["value"])

    result = []
    d = first
    while d <= last:
        result.append([d.isoformat(), int(totals[d])])
        d += timedelta(days=1)
    return result
