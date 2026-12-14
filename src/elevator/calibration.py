"""Window accounting and pre-specified search for F reference demand."""

from dataclasses import dataclass

from .controllers import FixedServiceCost
from .engine import Engine


WARMUP = 1800
END = 5400
REPLICATES = range(1, 6)


@dataclass(frozen=True)
class Window:
    arrivals: int
    completions: int
    start_waiting: int
    start_onboard: int
    end_waiting: int
    end_onboard: int

    def __post_init__(self):
        if any(type(v) is not int or v < 0 for v in vars(self).values()):
            raise ValueError("counts must be nonnegative integers")
        if not self.arrivals:
            raise ValueError("empty measurement window")
        if self.growth != self.arrivals - self.completions:
            raise ValueError("passenger conservation failed")

    @property
    def growth(self):
        return self.end_waiting + self.end_onboard - self.start_waiting - self.start_onboard

    @property
    def passed(self):
        return 100 * self.completions >= 95 * self.arrivals and 100 * self.growth <= 5 * self.arrivals


def measure(scenario):
    """Count events in (1800, 5400] using post-event snapshots at both ends."""
    if (scenario.arrivals_until_s, scenario.cutoff_s) != (END, END):
        raise ValueError("expected a continuous 5400 s input")
    engine = Engine(scenario.passengers, FixedServiceCost(), scenario.settings)
    engine.run(WARMUP)
    before = engine.counts()
    offset = len(engine.events)
    engine.run(END)
    after = engine.counts()
    if sum(after) != len(scenario.passengers):
        raise ValueError("unregistered passengers at end of calibration")
    events = engine.events[offset:]
    arrivals = sum(e.kind == "registered" for e in events)
    completions = sum(e.kind == "completed" for e in events)
    if arrivals != sum(after) - sum(before) or completions != after[2] - before[2]:
        raise ValueError("event totals disagree with engine snapshots")
    return Window(arrivals, completions, *before[:2], *after[:2])


def passes(windows):
    if len(windows) != len(REPLICATES):
        raise ValueError("expected five seeds")
    return all(w.passed for w in windows)


@dataclass(frozen=True)
class Grid:
    start_per_hour: int
    limit_per_hour: int
    coarse_step: int
    fine_step: int

    def __post_init__(self):
        if (any(type(v) is not int or v <= 0 for v in vars(self).values())
                or self.start_per_hour <= self.fine_step
                or self.limit_per_hour <= self.start_per_hour
                or (self.limit_per_hour - self.start_per_hour) % self.coarse_step
                or self.coarse_step % self.fine_step):
            raise ValueError("invalid rate grid")


def search(grid, evaluate):
    """Stop at the first failure on each grid. Never optimise on check seeds."""
    start, limit = grid.start_per_hour, grid.limit_per_hour
    coarse, fine = grid.coarse_step, grid.fine_step
    for upper in range(start, limit + 1, coarse):
        if not evaluate("search", upper):
            break
    else:
        raise ValueError("no failing upper bracket, review the grid")
    if upper == start:
        raise ValueError("no passing lower bracket, review the grid")
    candidate = upper - coarse
    for rate in range(candidate + fine, upper, fine):
        if not evaluate("search", rate):
            break
        candidate = rate
    checks = [evaluate("check", candidate + delta) for delta in (-fine, 0, fine)]
    return {"candidate_per_hour": candidate, "first_failure_per_hour": candidate + fine,
            "check_passed_below_at_above": checks, "review_required": checks != [True, True, False]}


def demand_levels(rates):
    base = {"morning": rates["morning"], "evening": rates["evening"],
            "lunch": min(rates["lunch_first"], rates["lunch_second"])}
    return {period: {"light": mu * 5 / 10, "high": mu * 9 / 10} for period, mu in base.items()}
