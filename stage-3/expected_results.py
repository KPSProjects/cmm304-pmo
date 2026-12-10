"""
Expected answers for every competency question (CQ), worked out independently of the
SPARQL queries.

Why this file exists: counting the rows a query returns only shows that it runs. To show
that it returns the RIGHT answer, each CQ is checked against an answer derived here from a
different source:
  - "data": computed in plain Python from the source CSV files in stage-2/data (the same
    files populate.py reads), never from the knowledge graph or a query;
  - "design": a fact fixed by the ontology design in Stage 1 and 2 (for example, the five
    sensor types, or that Sensor and Actuator are disjoint);
  - "external": a fact from outside the project, with its source named.

Each entry returns the expected set of key values for the query's first column (or a
boolean for ASK queries). run_cqs.py compares this with the query's answer on the
reasoned graph.
"""

import csv
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "stage-2" / "data"


def rows(name):
    with open(DATA / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def label(table, key):
    return {r["id"]: r["label"] for r in rows(table)}[key]


def _equipment_in(area):
    """Equipment directly in an area, plus anything that is part of that equipment."""
    eq = rows("equipment.csv")
    found = {r["id"] for r in eq if r["part_of"] == area}
    changed = True
    while changed:
        extra = {r["id"] for r in eq if r["part_of"] in found} - found
        found |= extra
        changed = bool(extra)
    return found


def _high_priority_alarms():
    # Design (populate.py, ISA-18.2 style): high-high and low-low limits give high priority alarms.
    return [r for r in rows("alarm_journal.csv") if r["limit_type"] in ("HighHighLimit", "LowLowLimit")]


def _equipment_of_tag(tag_name):
    return {r["tag_name"]: r["equipment"] for r in rows("sensors.csv")}[tag_name]


def expected():
    sensors = rows("sensors.csv")
    units = {r["id"]: r["label"] for r in rows("units.csv")}
    exp = {}

    # CQ1 design: the five defined sensor types in Stage 1 section 3.1.
    exp[1] = ("design", {"analyser", "flow sensor", "level sensor", "pressure sensor", "temperature sensor"})

    # CQ2 data: sensors whose equipment column is Reactor1.
    exp[2] = ("data", {r["label"] for r in sensors if r["equipment"] == "Reactor1"})

    # CQ3 data: the property and unit of Reactor 1's temperature sensor.
    s = next(r for r in sensors if r["id"] == "Reactor1TemperatureSensor")
    exp[3] = ("data", {s["property_label"]}, {units[s["unit"]]})

    # CQ4 data: equipment in the reaction area, including parts of that equipment.
    exp[4] = ("data", {label("equipment.csv", e) for e in _equipment_in("ReactionArea")})

    # CQ5 data: the latest Reactor1/Temperature reading.
    temp = [r for r in rows("readings.csv") if r["tag_name"] == "Reactor1/Temperature"]
    latest = max(temp, key=lambda r: r["timestamp"])
    exp[5] = ("data", {latest["timestamp"].replace("Z", "")}, {float(latest["value"])})

    # CQ6 data: high priority alarms raised between 08:30 and 09:30 on 20 November.
    window = [a for a in _high_priority_alarms() if "2026-11-20T08:30" <= a["timestamp"] < "2026-11-20T09:30"]
    exp[6] = ("data", {(a["tag_name"], a["timestamp"]) for a in window})

    # CQ7 data: equipment with at least one high priority alarm (no individual is asserted in the class).
    exp[7] = ("data", {label("equipment.csv", _equipment_of_tag(a["tag_name"])) for a in _high_priority_alarms()})

    # CQ8 design: Stage 2 declares Sensor, Actuator and Controller pairwise disjoint.
    exp[8] = ("design", True)

    # CQ9 data: number of sensors per area (equipment in the area, including its parts).
    areas = {r["id"]: r["label"] for r in rows("areas.csv") if r["part_of"]}
    counts = {}
    for area_id, area_label in areas.items():
        eq = _equipment_in(area_id)
        n = sum(1 for r in sensors if r["equipment"] in eq)
        if n:
            counts[area_label] = n
    exp[9] = ("data", counts)

    # CQ10 data: loops with an empty sensor, controller or actuator column.
    missing = set()
    for r in rows("control_loops.csv"):
        for part in ("sensor", "controller", "actuator"):
            if not r[part]:
                missing.add((r["label"], part))
    exp[10] = ("data", missing)

    # CQ11 data: equipment that no sensor row points to.
    with_sensor = {r["equipment"] for r in sensors}
    exp[11] = ("data", {r["label"] for r in rows("equipment.csv") if r["id"] not in with_sensor})

    # CQ12 data: readings above the high limit configured for their tag.
    high = {r["tag_name"]: float(r["value"]) for r in rows("alarm_limits.csv") if r["limit_type"] == "HighLimit"}
    exp[12] = ("data", {(r["tag_name"], r["timestamp"].replace("Z", "")) for r in rows("readings.csv")
                        if r["tag_name"] in high and float(r["value"]) > high[r["tag_name"]]})

    # CQ13 design: Sensor is declared a subclass of Instrument (Stage 1 glossary).
    exp[13] = ("design", True)

    # CQ14 data: maintenance done AFTER a high priority alarm, on the alarmed equipment,
    # its instruments, or the valves that act on it.
    maint = rows("maintenance.csv")
    actuators = rows("actuators.csv")
    result = set()
    for a in _high_priority_alarms():
        eq = _equipment_of_tag(a["tag_name"])
        targets = {eq} | {r["id"] for r in sensors if r["equipment"] == eq} \
            | {r["id"] for r in actuators if r.get("acts_on") == eq}
        for m in maint:
            if m["performed_on"] in targets and m["performed_at"] > a["timestamp"]:
                result.add(m["label"])
    exp[14] = ("data", result)

    # CQ15 data: every alarm in the journal, each linked to the IDV(4) fault (populate.py rule).
    fault = next(r for r in rows("fault_scenarios.csv") if r["id"] == "ReactorCoolingWaterFault")
    exp[15] = ("data", Counter(f"{fault['label']}, {fault['source_variable']}" for _ in rows("alarm_journal.csv")))

    # CQ16 external: headquarters country of each manufacturer, from each company's English
    # Wikipedia article (infobox "Headquarters"), checked 10 December 2026. The city is not
    # fixed here because Wikidata may record it at a different level (city or suburb).
    exp[16] = ("external", {"Emerson Electric": "United States", "Honeywell": "United States",
                            "Siemens": "Germany", "Yokogawa Electric": "Japan"})
    return exp


if __name__ == "__main__":
    for n, value in expected().items():
        print(f"CQ{n}: {value}")
