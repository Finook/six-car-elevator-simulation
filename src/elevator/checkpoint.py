"""Atomic, checksummed records for the stage-five batch jobs."""

import json
import os
from datetime import datetime, timezone
from uuid import uuid4

from .export import write_json
from .scenario import digest


def checksum(value):
    return digest(json.dumps(value, sort_keys=True, allow_nan=False).encode())


def publish(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{uuid4().hex}.tmp")
    write_json(temp, value)
    os.replace(temp, path)


def cached(path, key):
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        data = record["data"]
        if data["key"] == key and record["sha256"] == checksum(data):
            return data
    except (ValueError, KeyError, OSError, TypeError):
        pass
    return None


def save(path, key, commit, result):
    data = {"key": key, "commit": commit, "finished_utc": datetime.now(timezone.utc).isoformat(),
            **result}
    publish(path, {"sha256": checksum(data), "data": data})
    return data
