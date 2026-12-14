"""Simulation time on a nanosecond grid. Public times remain in seconds."""

TICKS_PER_SECOND = 1_000_000_000


def ticks(value: float) -> int:
    """Round seconds to the nearest tick, with ties to even."""
    return round(value * TICKS_PER_SECOND)


def seconds(value: int) -> float:
    return value / TICKS_PER_SECOND


def on_clock(value: float) -> float:
    return seconds(ticks(value))


def elapsed(end: float, start: float) -> float:
    return seconds(ticks(end) - ticks(start))
