"""Inputs for irrigation_plan: rain at the limit, on off days and during delays; run times next to `min_run`; windows that
are exactly full or one minute too short; ties in the order; zones that have to wait for the flow or the number of zones."""


def generate(rng):
    days, count = rng.choice([6, 8, 10, 12, 14, 16]), rng.randint(2, 7)
    rain_limit, min_run = rng.choice([3, 5, 8]), rng.choice([1, 4, 5, 6, 8, 10])
    percent, per_mm = rng.choice([33, 50, 75, 90, 95, 100, 101, 110, 125, 150]), rng.choice([0, 1, 1, 2, 2, 3])
    wet = rng.choice([0.1, 0.2, 0.35])
    rain = []
    for day in range(1, days + 1):  # rain days often come close together, but seldom at the end, so that delays run out
        near = any(amount >= rain_limit for amount in rain[-2:])
        rainy = rng.random() < (0.05 if day > days - 4 else 0.45 if near else wet)
        rain.append(rng.choice([rain_limit, rain_limit, rain_limit + 4] if rainy else [0, 0, 0, 1, 2, rain_limit - 1]))
    off_days = [day for day in range(1, days + 1)
                if rng.random() < (0.4 if rain[day - 1] >= rain_limit else 0.05 if day == days else 0.15)]
    rng.shuffle(off_days)
    max_flow = rng.choice([10, 20, 30])
    lengths = [min_run, min_run + 1, min_run + per_mm, min_run + 2 * per_mm, 20, 20, 25, 30, 40, rng.randint(1, 60)]
    zones = []
    for name in rng.sample(["lawn", "a", "b", "roses", "hedge", "pots", "herbs", "zz"], count):
        minutes = max(1, rng.choice(lengths) * 100 // percent + rng.choice([0, 0, 0, 1]))
        zones.append({"name": name, "first_due": rng.choice([1, 1, 1, 2, 2, 3, 5]), "interval": rng.choice([1, 2, 2, 2, 3, 4]),
                      "minutes": minutes, "flow": rng.choice([max_flow, max_flow // 2, max_flow // 2, max_flow // 2 + 1, 3]),
                      "covered": rng.random() < 0.35})
    # The window is just enough for some of the zones one after the other, or a minute less, or roomy.
    full = [-(-zone["minutes"] * percent // 100) for zone in zones]
    window = sum(rng.sample(full, rng.randint(1, min(3, count)))) + rng.choice([0, 0, 0, 0, -1, 1, 15, 60])
    opens = rng.choice([0, 300, 360, 1200])
    return {"rain": rain, "off_days": off_days, "rain_limit": rain_limit, "rain_delay": rng.choice([0, 1, 1, 1, 2, 2, 3]),
            "open": opens, "close": min(1440, opens + max(1, window)), "max_zones": rng.choice([1, 1, 2, 2, 3]),
            "max_flow": max_flow, "percent": percent, "minutes_per_mm": per_mm, "min_run": min_run, "zones": zones}
