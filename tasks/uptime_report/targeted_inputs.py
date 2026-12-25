"""Inputs for uptime_report, made to sit on the edges of the rules of spec.md."""
from datetime import datetime, timedelta

PROBES = ["ams", "b", "fra", "oslo", "nyc", "zz", "rio"]


def stamp(moment):
    return moment.strftime("%Y-%m-%d %H:%M")


def month_start(n):
    return datetime(n // 12, n % 12 + 1, 1)


def generate(rng):
    month = rng.randint(2001 * 12, 2098 * 12)
    if rng.random() < 0.25:
        month += (rng.choice([0, 1, 10, 11]) - month) % 12
    months = rng.choice([1, 1, 2, 2, 3])
    begin, end = month_start(month), month_start(month + months)
    quorum = rng.choice([1, 2, 2, 2, 3, 3])
    gap = rng.choice([0, 0, 1, 5, 10, 30, 60])
    least = rng.choice([0, 1, 2, 5, 10, 20, 60])
    notice = rng.choice([0, 1, 24, 48, 72, 720])

    reports, spots = [], []

    def report(probe, first, last):
        if last < first:
            first, last = last, first
        reports.append({"probe": probe, "start": stamp(first), "end": stamp(last)})

    minute = timedelta(minutes=1)
    for _ in range(rng.randint(3, 5)):
        # a cluster of short stretches; some lie over the start of a month or of the whole report
        edge = month_start(month + rng.randint(0, months))
        if rng.random() < 0.4:
            now = edge - rng.randint(0, 25) * minute
        else:
            now = begin + rng.randrange(int((end - begin) / minute) - 2000) * minute
        for _ in range(rng.choice([1, 2, 2, 3])):
            length = max(1, rng.choice([1, 2, 3, least, least, least - 1, least + 1, least - gap - 1, 25, rng.randint(1, 90)]))
            spots.append((now, now + length * minute))
            count = max(1, quorum + rng.choice([0, 0, 0, 0, 1, -1]))
            for probe in rng.sample(PROBES, count):
                if length > 2 and rng.random() < 0.25:  # one probe's two reports touch, overlap or leave a minute out
                    middle = now + rng.randrange(1, length - 1) * minute
                    report(probe, now, middle)
                    report(probe, middle + rng.choice([1, 1, 0, 2]) * minute, now + (length - 1) * minute)
                else:
                    report(probe, now, now + (length - 1 + rng.choice([0, 0, 0, 1])) * minute)
            now += (length + max(0, gap + rng.choice([0, 0, 0, 1, 1, -1]))) * minute
    reports = rng.sample(reports, min(len(reports), 34))

    windows = []
    for _ in range(rng.randint(3, 7)):
        first, last = rng.choice(spots)
        size = rng.choice([1, 5, 30, 60, 90, 600])
        start = rng.choice([first, first - minute, first + minute, last, last - minute, first - size * minute, first + size // 2 * minute,
                            month_start(month + rng.randint(0, months)) - rng.choice([0, 0, size // 2]) * minute,
                            begin + rng.randrange(int((end - begin) / minute)) * minute])
        stop = rng.choice([start + size * minute, start + size * minute, last, last + minute])
        if not start < stop <= start + timedelta(7):
            stop = start + size * minute
        windows.append((start, stop))
        if rng.random() < 0.3:  # another one overlaps it or touches it
            windows.append((stop - rng.choice([0, 0, 1, min(600, (stop - start) // minute)]) * minute, stop + size * minute))
    allowance = rng.choice([0, 1, 20, 60, 100, 500, 50_000, 50_000, rng.randint(1, 200)])
    if rng.random() < 0.05:  # a month that is all maintenance
        windows = windows[:3] + [(begin + timedelta(6 * n), begin + timedelta(6 * n + 6)) for n in range(6)]
        allowance = 50_000
    maintenance = []
    for start, stop in windows:
        lead = notice * 60 + rng.choice([0, 0, 0, 1, 600, -1, -1 if notice else 0])
        maintenance.append({"start": stamp(start), "end": stamp(stop), "announced": stamp(start - max(0, lead) * minute)})
    rng.shuffle(reports)
    rng.shuffle(maintenance)
    return {"first_month": f"{month // 12}-{month % 12 + 1:02}", "months": months, "reports": reports, "quorum": quorum,
            "join_gap": gap, "min_length": least, "maintenance": maintenance, "notice": notice, "allowance": allowance}
