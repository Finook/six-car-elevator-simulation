"""Reproducible synthetic passenger inputs for the reference building."""

from math import isfinite
from random import Random

from .clock import seconds, ticks
from .model import LUNCH_SWITCH, Period, Settings
from .scenario import COLUMNS, Scenario, read_passengers


# Percentages in incoming, outgoing, interfloor order.
MIXES = {
    "morning": (85, 10, 5),
    "evening": (10, 85, 5),
    "lunch_first": (20, 60, 20),
    "lunch_second": (60, 20, 20),
}
PERIODS = tuple(p.value for p in Period)
PURPOSES = ("pilot", "search", "check", "timing", "formal")


def mixture(profile, arrival_s):
    if profile == "lunch":
        profile = "lunch_first" if ticks(arrival_s) < ticks(LUNCH_SWITCH) else "lunch_second"
    return MIXES[profile]


def trip(rng, mix):
    roll = rng.randrange(100)
    upper = rng.randint(2, 19)
    if roll < mix[0]:
        return 1, upper
    if roll < mix[0] + mix[1]:
        return upper, 1
    other = rng.randint(2, 18)
    return upper, other + (other >= upper)


def mass(rng, location):
    while True:
        value = rng.normalvariate(location, 15)
        if 40 <= value <= 120:
            return value


def generate(profile, rate_h, purpose, replicate, *, level=None, location=75):
    """Use the same unit exponential, trip and mass streams across a search grid."""
    if purpose not in PURPOSES or type(replicate) is not int or replicate < 1:
        raise ValueError("expected a known purpose and positive integer replicate")
    if not isfinite(rate_h) or rate_h <= 0 or location not in (60, 75, 90):
        raise ValueError("invalid hourly rate or mass location")
    calibration = purpose in ("search", "check", "pilot")
    if calibration:
        if profile not in MIXES or level is not None:
            raise ValueError("calibration requires a stationary mixture without a level")
    elif profile not in PERIODS or level not in ("light", "high"):
        raise ValueError("expected a benchmark period and a demand level")

    seed = f"v1/{purpose}/{profile}/{level or 'grid'}/{replicate}"
    arrivals, trips, masses = (Random(seed + "/" + key) for key in ("arrival", "trip", "mass"))
    horizon, cutoff = (5400, 5400) if calibration else (3600, 10800)
    settings = Settings(period=Period(profile.split("_")[0]))
    rows = [",".join(COLUMNS)]
    cumulative = 0.0
    while True:
        cumulative += arrivals.expovariate(1.0)
        at = ticks(cumulative * 3600 / rate_h)
        if at >= ticks(horizon):
            break
        arrival = seconds(at)
        origin, destination = trip(trips, mixture(profile, arrival))
        rows.append(f"{len(rows)},{arrival:.9f},{origin},{destination},{mass(masses, location)}")
    raw = ("\n".join(rows) + "\n").encode("ascii")
    people = read_passengers(raw, settings, horizon)
    windows = [{"from_s": 0, "percent": list(mixture(profile, 0))}]
    if profile == "lunch":
        windows.append({"from_s": LUNCH_SWITCH, "percent": list(mixture(profile, LUNCH_SWITCH))})
    traffic = dict(profile=profile, seed=seed, rate_per_hour=rate_h, windows=windows,
                   mass_location_kg=location, mass_sd_kg=15, mass_bounds_kg=[40, 120])
    name = f"{purpose}_{profile}_{level or rate_h}_{replicate:03d}_{location}"
    return Scenario(name, settings, horizon, cutoff, people, raw, traffic)
