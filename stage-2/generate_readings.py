"""
Generate sensor readings and a SCADA style alarm journal for the
Tennessee Eastman Process (TEP) reference plant.

What it does, step by step:
  1. Reads every sensor and its normal operating value from data/sensors.csv.
     The normal values are the published TEP base case (Downs and Vogel, 1993).
  2. Simulates two hours of readings, one every 3 minutes (the TEP sample
     interval), with small random noise around each normal value.
  3. Applies an illustrative fault scenario: at 08:30 the reactor cooling water
     inlet temperature steps up (TEP disturbance IDV(4)) while the reactor
     temperature loop is in manual, so the reactor heats up. At 09:00 the loop
     is returned to automatic and the temperature recovers.
  4. Compares every reading with the alarm limits in data/alarm_limits.csv and
     writes an alarm whenever a limit is first crossed.

Outputs (both in data/):
  readings.csv       one row per reading: timestamp, tag_name, value
  alarm_journal.csv  one row per alarm: timestamp, tag_name, limit_type, value

These readings are generated, not taken from a TEP simulation run. They are
realistic in scale and behaviour, and the script is fully repeatable (fixed
random seed). To use a real TEP dataset instead, replace readings.csv with a
file in the same three-column format and rerun populate.py.

Run:  python generate_readings.py
"""

import csv
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA = Path(__file__).parent / "data"
START = datetime(2026, 11, 20, 8, 0, tzinfo=timezone.utc)
SAMPLES = 41                 # 08:00 to 10:00 inclusive
STEP_MINUTES = 3             # TEP sample interval
NOISE = 0.0015               # standard deviation as a fraction of the normal value
FAULT_START = 30             # minutes after START (08:30)
MANUAL_END = 60              # loop back in automatic at 09:00
SEED = 304                   # fixed seed so every run gives the same data


def fault_offset(tag_name, minute):
    """Extra amount added to a normal value during the fault scenario."""
    if minute < FAULT_START:
        return 0.0
    if minute <= MANUAL_END:
        rise = 1 - math.exp(-(minute - FAULT_START) / 8)   # heats up towards a new level
    else:
        peak = 1 - math.exp(-(MANUAL_END - FAULT_START) / 8)
        rise = peak * math.exp(-(minute - MANUAL_END) / 6)  # recovers once back in automatic

    if tag_name == "Reactor1/Temperature":
        return 13.5 * rise
    if tag_name == "Reactor1/Pressure":
        return 13.5 * rise * 10           # pressure follows temperature
    if tag_name == "Reactor1/CoolingWaterOutletTemperature":
        # The disturbance persists, so the outlet stays a little warmer after recovery.
        return 4.5 * rise + (2.0 if minute > MANUAL_END else 0.0)
    return 0.0


def crosses(limit_type, value, limit):
    if limit_type in ("HighLimit", "HighHighLimit"):
        return value > limit
    return value < limit


def main():
    random.seed(SEED)
    sensors = list(csv.DictReader(open(DATA / "sensors.csv", newline="", encoding="utf-8")))
    limits = list(csv.DictReader(open(DATA / "alarm_limits.csv", newline="", encoding="utf-8")))

    readings = []
    for i in range(SAMPLES):
        minute = i * STEP_MINUTES
        timestamp = START + timedelta(minutes=minute)
        for sensor in sensors:
            normal = float(sensor["normal_value"])
            value = normal + random.gauss(0, abs(normal) * NOISE) + fault_offset(sensor["tag_name"], minute)
            readings.append({
                "timestamp": timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "tag_name": sensor["tag_name"],
                "value": f"{value:.4g}" if abs(value) < 1 else f"{value:.2f}",
            })

    # Alarm journal: raise an alarm the first time a reading crosses a limit,
    # and again only after the value has returned inside the limit.
    alarms = []
    active = set()
    for row in readings:
        for limit in limits:
            if limit["tag_name"] != row["tag_name"]:
                continue
            key = (limit["tag_name"], limit["limit_type"])
            if crosses(limit["limit_type"], float(row["value"]), float(limit["value"])):
                if key not in active:
                    active.add(key)
                    alarms.append({
                        "timestamp": row["timestamp"],
                        "tag_name": row["tag_name"],
                        "limit_type": limit["limit_type"],
                        "value": row["value"],
                    })
            else:
                active.discard(key)

    with open(DATA / "readings.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["timestamp", "tag_name", "value"])
        writer.writeheader()
        writer.writerows(readings)

    with open(DATA / "alarm_journal.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["timestamp", "tag_name", "limit_type", "value"])
        writer.writeheader()
        writer.writerows(alarms)

    print(f"Wrote {len(readings)} readings and {len(alarms)} alarms to {DATA}")


if __name__ == "__main__":
    main()
