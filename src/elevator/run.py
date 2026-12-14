"""Execute a scenario once, freezing service outcomes before the diagnostic tail."""

from dataclasses import dataclass
from math import floor
from statistics import fmean
from time import perf_counter_ns

from .clock import elapsed, on_clock
from .engine import Engine
from .model import Event, Snapshot
from .scenario import POLICIES, Scenario


class TimedPolicy:
    def __init__(self, policy):
        self.policy = policy
        self.elapsed_ns = 0
        self.calls = 0

    def measure(self, method, *args):
        start = perf_counter_ns()
        result = method(*args)
        self.elapsed_ns += perf_counter_ns() - start
        self.calls += 1
        return result

    def choose_assignment(self, snapshot, request):
        return self.measure(self.policy.choose_assignment, snapshot, request)

    def choose_standby(self, snapshot, car):
        return self.measure(self.policy.choose_standby, snapshot, car)


@dataclass(frozen=True)
class Journey:
    id: int
    origin: int
    destination: int
    registered_s: float
    boarded_s: float | None
    completed_s: float | None


@dataclass
class Run:
    policy: str
    status: str
    service_state: Snapshot
    journeys: tuple[Journey, ...]
    events: tuple[Event, ...]
    service_event_count: int
    trace_end_s: float
    last_standby_arrival_s: float | None
    calendar_empty_s: float | None
    metrics: dict
    car_metrics: list[dict]
    decision_ns: int
    decision_calls: int


def fleet_metrics(settings, events, end):
    cars = [dict(car_id=i + 1, distance_m=0.0, empty_distance_m=0.0,
                 occupied_s=0.0, stops=0) for i in range(settings.cars)]
    motion = {}
    occupancy = [0] * settings.cars
    occupied_since = {}

    def add_segment(car_id, at):
        start = motion.pop(car_id)
        pos = settings.position(start.floor, start.target_floor, elapsed(at, start.time))
        distance = abs(pos - start.floor) * settings.floor_height
        car = cars[car_id - 1]
        car["distance_m"] += distance
        if occupancy[car_id - 1] == 0:
            car["empty_distance_m"] += distance

    for e in events:
        if e.car_id is None:
            continue
        i = e.car_id - 1
        if e.kind == "boarded":
            if occupancy[i] == 0:
                occupied_since[i] = e.time
            occupancy[i] += 1
        elif e.kind == "completed":
            occupancy[i] -= 1
            if occupancy[i] == 0:
                cars[i]["occupied_s"] += elapsed(e.time, occupied_since.pop(i))
        elif e.kind == "departed":
            motion[e.car_id] = e
        elif e.kind == "arrived":
            add_segment(e.car_id, e.time)
        elif e.kind == "opening":
            cars[i]["stops"] += 1
    for car_id in tuple(motion):
        add_segment(car_id, end)
    for i, start in occupied_since.items():
        cars[i]["occupied_s"] += elapsed(end, start)
    return cars


def service_metrics(journeys, events, end, total, settings, cars):
    waits = sorted(elapsed(j.boarded_s, j.registered_s) for j in journeys if j.boarded_s is not None)
    durations = [elapsed(j.completed_s, j.registered_s) for j in journeys if j.completed_s is not None]
    queue = peak = 0
    for e in events:
        if e.kind == "registered":
            queue += 1
            peak = max(peak, queue)
        elif e.kind == "boarded":
            queue -= 1
    p95 = mean_wait = over120 = None
    if waits and len(waits) == total:
        index = (total - 1) * 0.95
        low = floor(index)
        p95 = waits[low] + (index - low) * (waits[min(low + 1, total - 1)] - waits[low])
        mean_wait = fmean(waits)
        over120 = sum(w > 120 for w in waits) / total
    return dict(input_count=total, registered=len(journeys), waiting=queue,
                onboard=len(waits) - len(durations), completed=len(durations),
                mean_wait_s=mean_wait, p95_wait_s=p95, wait_over_120_fraction=over120,
                mean_journey_s=fmean(durations) if durations and len(durations) == total else None,
                completion_s=end if len(durations) == total and total else None,
                peak_queue=peak, rejections=sum(e.kind == "rejected" for e in events),
                distance_m=sum(c["distance_m"] for c in cars),
                empty_distance_m=sum(c["empty_distance_m"] for c in cars),
                stops=sum(c["stops"] for c in cars),
                occupied_utilisation=(sum(c["occupied_s"] for c in cars) / (end * settings.cars)
                                      if end else None))


def last_standby_arrival(events):
    targets = {}
    last = None
    # A call accepted en route may turn the standby landing into a service stop.
    openings = {(e.time, e.car_id) for e in events if e.kind == "opening"}
    for e in events:
        if e.kind == "standby_selected":
            targets[e.car_id] = e.target_floor
        elif e.kind == "arrived" and targets.pop(e.car_id, None) == e.floor:
            if (e.time, e.car_id) not in openings:
                last = e.time
    return last


def execute(scenario: Scenario, policy: str) -> Run:
    scenario.check_policy(policy)
    timer = TimedPolicy(POLICIES[policy]())
    engine = Engine(scenario.passengers, timer, scenario.settings)
    total = len(scenario.passengers)
    cutoff = on_clock(scenario.cutoff_s)
    while (at := engine.next_time()) is not None and at <= cutoff:
        engine.step()
        if engine.counts()[2] == total:
            break
    complete = engine.counts()[2] == total
    drained = engine.now if engine.next_time() is None else None
    if not complete:
        engine.run(until=cutoff)
    state = engine.snapshot()
    records = tuple(Journey(p.id, p.origin, p.destination, *engine.timestamps(p.id))
                    for p in sorted(scenario.passengers, key=lambda p: p.id) if on_clock(p.arrival) <= state.now)
    service_events = tuple(engine.events)
    cars = fleet_metrics(scenario.settings, service_events, state.now)
    metrics = service_metrics(records, service_events, state.now, total, scenario.settings, cars)
    decision_ns, calls = timer.elapsed_ns, timer.calls
    # The audit tail is bounded by the same absolute cutoff, even after success.
    while (at := engine.next_time()) is not None and at <= cutoff:
        engine.step()
    if engine.next_time() is None:
        if drained is None:
            drained = engine.now
    else:
        engine.run(until=cutoff)
    events = tuple(engine.events)
    return Run(policy, "complete" if complete else "cutoff", state, records, events,
               len(service_events), engine.now, last_standby_arrival(events), drained,
               metrics, cars, decision_ns, calls)
