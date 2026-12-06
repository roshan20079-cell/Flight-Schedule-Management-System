"""
Automated tests for the Flight Schedule Management System API.
Each test maps to a test case ID from Section 5 of the project report.

Run from the repository root:   python -m pytest tests -v
"""
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "backend"))
import app as fsms  # noqa: E402


@pytest.fixture
def client():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    fsms.app.config.update(DATABASE=path, TESTING=True)
    fsms.init_db()
    with fsms.app.test_client() as c:
        yield c
    os.remove(path)


def token(client, user, pwd):
    return {"Authorization": "Bearer " + client.post("/api/auth/login", json={"username": user, "password": pwd}).json["token"]}


FLIGHT = {"flight_no": "AI202", "origin": "VGA", "destination": "HYD", "departure": "2026-12-10T12:00",
          "arrival": "2026-12-10T13:15", "aircraft": "VT-XYZ", "gate": "G2"}


def test_tc01_valid_login(client):
    assert client.post("/api/auth/login", json={"username": "ops", "password": "ops123"}).status_code == 200


def test_tc02_invalid_password(client):
    r = client.post("/api/auth/login", json={"username": "ops", "password": "wrong"})
    assert r.status_code == 401 and "Invalid" in r.json["error"]


def test_tc03_create_schedule(client):
    r = client.post("/api/flights", json=FLIGHT, headers=token(client, "ops", "ops123"))
    assert r.status_code == 201 and r.json["message"] == "Schedule saved"


def test_tc04_overlapping_schedule(client):
    clash = {**FLIGHT, "aircraft": "VT-ABC", "departure": "2026-12-10T07:00", "arrival": "2026-12-10T09:00"}
    r = client.post("/api/flights", json=clash, headers=token(client, "ops", "ops123"))
    assert r.status_code == 409 and r.json["conflicts"]


def test_tc05_assign_qualified_crew(client):
    r = client.post("/api/flights/1/crew", json={"crew_id": 1, "aircraft_type": "A320"},
                    headers=token(client, "crew", "crew123"))
    assert r.status_code == 201


def test_tc06_duty_limit_blocked(client):
    ops, crew = token(client, "ops", "ops123"), token(client, "crew", "crew123")
    client.post("/api/flights", json={**FLIGHT, "flight_no": "AI900", "aircraft": "VT-L1", "gate": "G5",
                                      "departure": "2026-12-10T09:00", "arrival": "2026-12-10T17:00"}, headers=ops)
    client.post("/api/flights/1/crew", json={"crew_id": 1}, headers=crew)    # 2.5 h
    r = client.post("/api/flights/2/crew", json={"crew_id": 1}, headers=crew)  # + 8 h = 10.5 h
    assert r.status_code == 409 and any("duty" in p for p in r.json["problems"])


def test_tc07_gate_conflict(client):
    clash = {**FLIGHT, "gate": "G1", "departure": "2026-12-10T07:00", "arrival": "2026-12-10T09:00"}
    r = client.post("/api/flights", json=clash, headers=token(client, "ops", "ops123"))
    assert r.status_code == 409 and any("Gate" in c for c in r.json["conflicts"])


def test_tc10_status_delayed_and_tc13_notification(client):
    r = client.patch("/api/flights/1/status", json={"status": "Delayed"}, headers=token(client, "ops", "ops123"))
    assert r.status_code == 200
    assert any("Delayed" in n["message"] for n in client.get("/api/notifications").json)


def test_tc11_passenger_search(client):
    r = client.get("/api/flights?flight_no=AI101")
    assert r.status_code == 200 and r.json[0]["destination"] == "DEL"


def test_tc12_schedule_report(client):
    r = client.get("/api/reports/schedule", headers=token(client, "ops", "ops123"))
    assert r.status_code == 200 and r.json["total_flights"] == 1


def test_tc14_unauthorized_access(client):
    assert client.post("/api/flights", json=FLIGHT).status_code == 401
    r = client.post("/api/flights", json=FLIGHT, headers=token(client, "airport", "airport123"))
    assert r.status_code == 403


def test_tc15_update_crew_leave(client):
    crew = token(client, "crew", "crew123")
    assert client.patch("/api/crew/2/availability", json={"available": False}, headers=crew).status_code == 200
    r = client.post("/api/flights/1/crew", json={"crew_id": 2}, headers=crew)
    assert r.status_code == 409


def test_tc16_priority_flight_listed_first(client):
    client.post("/api/flights", json={**FLIGHT, "priority": 1}, headers=token(client, "ops", "ops123"))
    assert client.get("/api/flights").json[0]["flight_no"] == "AI202"
