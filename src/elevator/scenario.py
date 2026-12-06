"""Load validated scenario settings and an immutable passenger input."""

import csv
import hashlib
import io
import json
from dataclasses import asdict, dataclass, fields
from math import isfinite
from pathlib import Path

from .controllers import FixedServiceCost, NearestCar, TimeAdaptive, sector
from .model import Passenger, Period, Settings


POLICIES = {"N": NearestCar, "F": FixedServiceCost, "T": TimeAdaptive}
COLUMNS = ("id", "arrival_s", "origin", "destination", "mass_kg")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def number(value, name):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value


@dataclass(frozen=True)
class Scenario:
    name: str
    settings: Settings
    arrivals_until_s: float
    cutoff_s: float
    passengers: tuple[Passenger, ...]
    input_bytes: bytes
    traffic: dict

    def config(self):
        return {"scenario_id": self.name, "settings": asdict(self.settings),
                "arrivals_until_s": self.arrivals_until_s, "cutoff_s": self.cutoff_s,
                "passengers": "input.csv", "traffic": self.traffic}

    @property
    def config_hash(self):
        return digest(json.dumps(self.config(), sort_keys=True, allow_nan=False).encode())

    def check_policy(self, policy):
        if policy not in POLICIES:
            raise ValueError(f"Unknown policy: {policy}")
        if policy == "T":
            sector(self.settings, 1)


def read_passengers(raw, settings, arrivals_until):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if sorted(reader.fieldnames or []) != sorted(COLUMNS):
        raise ValueError(f"CSV header must contain {', '.join(COLUMNS)}")
    passengers, ids = [], set()
    try:
        for row in reader:
            if None in row or any(not value for value in row.values()):
                raise ValueError("wrong number of fields or empty field")
            pid, origin, dest = (int(row[key]) for key in ("id", "origin", "destination"))
            arrival, mass = float(row["arrival_s"]), float(row["mass_kg"])
            if pid in ids:
                raise ValueError(f"duplicate passenger ID {pid}")
            if not 0 <= arrival < arrivals_until:
                raise ValueError(f"arrival_s must be in [0, {arrivals_until})")
            if not settings.serves(origin) or not settings.serves(dest) or origin == dest:
                raise ValueError(f"invalid journey floors {origin} -> {dest}")
            if not 0 < mass <= settings.max_kg:
                raise ValueError(f"mass_kg must be positive and fit an empty car ({settings.max_kg} kg)")
            passengers.append(Passenger(pid, arrival, origin, dest, mass))
            ids.add(pid)
    except (ValueError, csv.Error) as exc:
        raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
    return tuple(passengers)


def load_scenario(path):
    path = Path(path)
    try:
        config = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(config, dict):
            raise ValueError("scenario must be a JSON object")
        allowed = {"scenario_id", "passengers", "settings", "arrivals_until_s", "cutoff_s", "traffic"}
        if extra := config.keys() - allowed:
            raise ValueError(f"unknown scenario fields: {sorted(extra)}")
        for key in ("scenario_id", "passengers"):
            if not isinstance(config.get(key), str) or not config[key].strip():
                raise ValueError(f"{key} must be a non-empty string")
        options = config.get("settings", {})
        if not isinstance(options, dict):
            raise ValueError("settings must be an object")
        for key, value in options.items():
            if key not in {f.name for f in fields(Settings)}:
                raise ValueError(f"unknown setting: {key}")
            if key != "period":
                number(value, key)
        settings = Settings(**{**options, "period": Period(options.get("period", "morning"))})
        arrivals = number(config.get("arrivals_until_s", 3600), "arrivals_until_s")
        cutoff = number(config.get("cutoff_s", 10800), "cutoff_s")
        if not 0 < arrivals <= cutoff:
            raise ValueError("require 0 < arrivals_until_s <= cutoff_s")
        traffic = config.get("traffic", {})
        if not isinstance(traffic, dict):
            raise ValueError("traffic must be an object containing input provenance")
        json.dumps(traffic, allow_nan=False)
        csv_path = path.parent / config["passengers"]
        raw = csv_path.read_bytes()
        try:
            people = read_passengers(raw, settings, arrivals)
        except (ValueError, csv.Error) as exc:
            raise ValueError(f"{csv_path}: {exc}") from exc
        return Scenario(config["scenario_id"], settings, arrivals, cutoff, people, raw, traffic)
    except (ValueError, OSError, TypeError, OverflowError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
