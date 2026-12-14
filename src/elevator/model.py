"""Physical parameters and immutable values exchanged with dispatchers."""

from dataclasses import dataclass
from enum import StrEnum
from math import isfinite, sqrt
from typing import Protocol

from .clock import seconds, ticks


class Period(StrEnum):
    MORNING = "morning"
    EVENING = "evening"
    LUNCH = "lunch"


LUNCH_SWITCH = 1800.0


@dataclass(frozen=True, slots=True)
class Settings:
    cars: int = 6
    floors: int = 19
    floor_height: float = 4.0
    speed: float = 4.0
    acceleration: float = 1.0
    opening: float = 2.0
    closing: float = 2.0
    dwell: float = 2.0
    transfer: float = 1.0
    max_people: int = 24
    max_kg: float = 1800.0
    estimate_kg: float = 75.0
    recovery_wait: float = 120.0
    period: Period = Period.MORNING
    ride_weight: float = 0.25
    sector_penalty: float = 15.0

    def __post_init__(self):
        for name in ("cars", "floors", "max_people"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.floors < 2:
            raise ValueError("at least two floors are required")
        for name in ("floor_height", "speed", "acceleration", "opening", "closing",
                     "transfer", "max_kg", "estimate_kg", "recovery_wait"):
            value = getattr(self, name)
            if not isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        if not isfinite(self.dwell) or self.dwell < 0:
            raise ValueError("dwell must be finite and nonnegative")
        for name in ("opening", "closing", "transfer", "recovery_wait", "dwell"):
            value = getattr(self, name)
            if value and ticks(value) == 0:
                raise ValueError(f"{name} rounds to zero at nanosecond resolution")
        if self.estimate_kg > self.max_kg:
            raise ValueError("the car must permit one estimated passenger")
        Period(self.period)
        for name in ("ride_weight", "sector_penalty"):
            value = getattr(self, name)
            if not isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")

    def serves(self, floor: int) -> bool:
        return type(floor) is int and 1 <= floor <= self.floors

    def travel_time(self, start: int, target: int) -> float:
        return seconds(self.travel_ticks(start, target))

    def travel_ticks(self, start: int, target: int) -> int:
        """Quantise each rest-to-rest segment once, before adding it to the clock."""
        distance = abs(target - start) * self.floor_height
        if distance < self.speed ** 2 / self.acceleration:
            duration = 2 * sqrt(distance / self.acceleration)
        else:
            duration = distance / self.speed + self.speed / self.acceleration
        interval = ticks(duration)
        if start != target and not interval:
            raise ValueError("travel time rounds to zero at nanosecond resolution")
        return interval

    def position(self, start: int, target: int, elapsed: float) -> float:
        """Return the continuous floor coordinate during a rest-to-rest segment."""
        duration = self.travel_time(start, target)
        elapsed = min(max(0.0, elapsed), duration)
        ramp = min(duration / 2, self.speed / self.acceleration)
        if elapsed <= ramp:
            metres = self.acceleration * elapsed ** 2 / 2
        elif elapsed >= duration - ramp:
            remaining = self.acceleration * (duration - elapsed) ** 2 / 2
            metres = abs(target - start) * self.floor_height - remaining
        else:
            metres = self.speed * (elapsed - ramp / 2)
        direction = 1 if target >= start else -1
        return start + direction * metres / self.floor_height


@dataclass(frozen=True, slots=True)
class Passenger:
    """Private scenario input. Only registered Request values reach dispatch."""

    id: int
    arrival: float
    origin: int
    destination: int
    mass: float

    def validate(self, settings, existing_ids):
        if type(self.id) is not int or self.id in existing_ids:
            raise ValueError(f"invalid or duplicate passenger ID: {self.id}")
        if not isfinite(self.arrival) or self.arrival < 0:
            raise ValueError(f"invalid arrival_s for passenger {self.id}")
        if (not settings.serves(self.origin) or not settings.serves(self.destination)
                or self.origin == self.destination):
            raise ValueError(f"invalid journey floors for passenger {self.id}: {self.origin} -> {self.destination}")
        if not isfinite(self.mass) or not 0 < self.mass <= settings.max_kg:
            raise ValueError(f"passenger {self.id} mass_kg must be positive and fit an empty car")


class State(StrEnum):
    WAITING = "waiting"
    ONBOARD = "onboard"
    COMPLETED = "completed"


class Phase(StrEnum):
    IDLE = "idle"
    MOVING = "moving"
    OPENING = "opening"
    ALIGHTING = "alighting"
    READY = "boarding list locked"
    BOARDING = "boarding"
    EXITING = "rejected entrant exiting"
    DWELL = "open dwell"
    CLOSING = "closing"


@dataclass(frozen=True, slots=True)
class Request:
    id: int
    arrival: float
    origin: int
    destination: int
    state: State
    car_id: int | None
    recovery: bool


@dataclass(frozen=True, slots=True)
class Stop:
    floor: int
    pickups: tuple[int, ...] = ()
    dropoffs: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class CarView:
    """load_kg is the last stable measurement for confirmed occupants.

    During a rejected exit the trial reading remains in the private physical trace.
    The current motion target or active service stop is route[0].
    """

    id: int
    position: float
    direction: int
    phase: Phase
    remaining: float
    route: tuple[Stop, ...]
    onboard: tuple[int, ...]
    load_kg: float
    boarding_locked: bool
    dwell_remaining: float
    exclusive: int | None


@dataclass(frozen=True, slots=True)
class Snapshot:
    now: float
    settings: Settings
    cars: tuple[CarView, ...]
    requests: tuple[Request, ...]


@dataclass(frozen=True, slots=True)
class Assignment:
    car_id: int
    pickup: int
    dropoff: int


class AssignmentDispatcher(Protocol):
    def choose_assignment(self, snapshot: Snapshot, request: Request) -> Assignment | None: ...


class Dispatcher(AssignmentDispatcher, Protocol):
    def choose_standby(self, snapshot: Snapshot, car: CarView) -> int | None: ...


@dataclass(frozen=True, slots=True)
class Event:
    time: float
    kind: str
    car_id: int | None = None
    floor: int | None = None
    passenger_id: int | None = None
    load_kg: float | None = None
    target_floor: int | None = None
