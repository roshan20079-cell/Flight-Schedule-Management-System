"""
Conflict detection module - Flight Schedule Management System.

Implements the checks described in Section 4.5 of the project report:
  * overlapping schedules for the same aircraft
  * crew availability, leave, qualification and duty-time limits
  * gate / ground-resource overlap
  * minimum turnaround time for an aircraft
"""
from datetime import datetime, timedelta

MIN_TURNAROUND_MINUTES = 45      # minimum ground time between two flights of one aircraft
MAX_DUTY_HOURS_PER_DAY = 10      # configured crew duty-time limit


def _dt(value):
    """Parse an ISO 'YYYY-MM-DDTHH:MM' string into a datetime."""
    return value if isinstance(value, datetime) else datetime.fromisoformat(value)


def overlaps(start_a, end_a, start_b, end_b):
    """True when the two time intervals [start, end) overlap."""
    return _dt(start_a) < _dt(end_b) and _dt(start_b) < _dt(end_a)


def check_aircraft_conflicts(new, existing):
    """Same aircraft cannot fly two overlapping schedules or skip turnaround time."""
    conflicts = []
    gap = timedelta(minutes=MIN_TURNAROUND_MINUTES)
    for f in existing:
        if f["id"] == new.get("id") or f["aircraft"] != new["aircraft"] or f["status"] == "Cancelled":
            continue
        if overlaps(new["departure"], new["arrival"], f["departure"], f["arrival"]):
            conflicts.append(f"Aircraft {new['aircraft']} already scheduled on {f['flight_no']}")
        elif overlaps(_dt(new["departure"]) - gap, _dt(new["arrival"]) + gap, f["departure"], f["arrival"]):
            conflicts.append(
                f"Turnaround below {MIN_TURNAROUND_MINUTES} min between {new['flight_no']} and {f['flight_no']}"
            )
    return conflicts


def check_gate_conflicts(new, existing):
    """A gate can serve only one flight at a time."""
    if not new.get("gate"):
        return []
    return [
        f"Gate {new['gate']} occupied by {f['flight_no']}"
        for f in existing
        if f["id"] != new.get("id")
        and f["status"] != "Cancelled"
        and f.get("gate") == new["gate"]
        and f["origin"] == new["origin"]
        and overlaps(new["departure"], new["arrival"], f["departure"], f["arrival"])
    ]


def check_crew_assignment(crew, flight, crew_flights, required_qualification=None):
    """Validate a crew member against leave, qualification, overlap and duty-time rules."""
    problems = []
    if not crew["available"]:
        problems.append(f"{crew['name']} is on leave / unavailable")
    if required_qualification and required_qualification not in crew["qualifications"].split(","):
        problems.append(f"{crew['name']} lacks qualification '{required_qualification}'")

    day = _dt(flight["departure"]).date()
    duty = _dt(flight["arrival"]) - _dt(flight["departure"])
    for f in crew_flights:
        if overlaps(flight["departure"], flight["arrival"], f["departure"], f["arrival"]):
            problems.append(f"{crew['name']} already assigned to overlapping flight {f['flight_no']}")
        if _dt(f["departure"]).date() == day:
            duty += _dt(f["arrival"]) - _dt(f["departure"])
    if duty > timedelta(hours=MAX_DUTY_HOURS_PER_DAY):
        problems.append(f"{crew['name']} would exceed {MAX_DUTY_HOURS_PER_DAY}h duty limit")
    return problems


def detect_schedule_conflicts(new, existing):
    """Run every schedule-level check and return a list of conflict messages."""
    if _dt(new["arrival"]) <= _dt(new["departure"]):
        return ["Arrival time must be after departure time"]
    return check_aircraft_conflicts(new, existing) + check_gate_conflicts(new, existing)
