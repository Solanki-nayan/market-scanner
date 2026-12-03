"""Tiny JSON state file (committed to the repo with the log) so repeated / retried / catch-up runs stay idempotent.

Keys used:
  last_scan_data_date   candle date of the last COMPLETED scan (even one that found no signals)
  last_morning_date     calendar date (IST) of the last morning brief
  catchup_tried_for     session date for which a morning catch-up scan was already attempted
"""
from __future__ import annotations

import json
from pathlib import Path


class State:
    def __init__(self, path):
        self.path = Path(path)
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(self.data, dict):
                self.data = {}
        except (OSError, ValueError):
            self.data = {}

    def get(self, key: str, default: str = "") -> str:
        v = self.data.get(key, default)
        return default if v is None else str(v)

    def set(self, key: str, value) -> None:
        self.data[key] = value

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
