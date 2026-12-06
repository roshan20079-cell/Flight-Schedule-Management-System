"""
Flight Schedule Management System - REST API (Flask).

Run:   python app.py            -> http://127.0.0.1:5000
Docs:  see api/API_Documentation.md
"""
import os
import secrets
import sqlite3
from datetime import datetime
from functools import wraps

from flask import Flask, g, jsonify, request, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash

from conflict_detection import check_crew_assignment, detect_schedule_conflicts

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")
STATUSES = {"Scheduled", "Boarding", "Delayed", "Cancelled", "Departed", "Arrived"}

app = Flask(__name__, static_folder=None)
app.config["DATABASE"] = os.environ.get("FSMS_DB", os.path.join(BASE_DIR, "fsms.db"))
TOKENS = {}  # token -> {"username", "role"}  (in-memory session store for the prototype)


# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(seed=True):
    db = sqlite3.connect(app.config["DATABASE"])
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
        db.executescript(f.read())
    if seed and not db.execute("SELECT 1 FROM users").fetchone():
        users = [("admin", "admin123", "admin"), ("ops", "ops123", "operations"),
                 ("crew", "crew123", "crew_scheduler"), ("airport", "airport123", "airport_ops"),
                 ("atc", "atc123", "atc")]
        db.executemany("INSERT INTO users (username, password_hash, role) VALUES (?,?,?)",
                       [(u, generate_password_hash(p), r) for u, p, r in users])
        db.executemany("INSERT INTO crew (name, role, qualifications, available) VALUES (?,?,?,?)", [
            ("Capt. R. Sharma", "Captain", "A320,B737", 1),
            ("F/O K. Reddy", "First Officer", "A320", 1),
            ("S. Priya", "Cabin Crew", "A320,B737,ATR72", 1),
            ("Capt. M. Rao", "Captain", "B737", 0),
        ])
        db.execute("""INSERT INTO flights (flight_no, origin, destination, departure, arrival, aircraft, gate)
                      VALUES ('AI101','VGA','DEL','2026-12-10T06:00','2026-12-10T08:30','VT-ABC','G1')""")
    db.commit()
    db.close()


def rows(cursor):
    return [dict(r) for r in cursor.fetchall()]


def now():
    return datetime.now().isoformat(timespec="minutes")


def notify(flight_id, message):
    get_db().execute("INSERT INTO notifications (flight_id, message, created_at) VALUES (?,?,?)",
                     (flight_id, message, now()))


# ---------------------------------------------------------------- auth
def require_role(*roles):
    """Role-based access control decorator (report 2.2 / TC14)."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            token = request.headers.get("Authorization", "").replace("Bearer ", "")
            user = TOKENS.get(token)
            if not user:
                return jsonify(error="Authentication required"), 401
            if roles and user["role"] not in roles and user["role"] != "admin":
                return jsonify(error="Access denied"), 403
            g.user = user
            return fn(*args, **kwargs)
        return wrapper
    return decorator


@app.post("/api/auth/login")
def login():
    data = request.get_json(force=True)
    user = get_db().execute("SELECT * FROM users WHERE username = ?", (data.get("username"),)).fetchone()
    if not user or not check_password_hash(user["password_hash"], data.get("password", "")):
        return jsonify(error="Invalid username or password"), 401
    token = secrets.token_hex(16)
    TOKENS[token] = {"username": user["username"], "role": user["role"]}
    return jsonify(token=token, role=user["role"])


# ---------------------------------------------------------------- flights
FLIGHT_FIELDS = ("flight_no", "origin", "destination", "departure", "arrival", "aircraft")


@app.get("/api/flights")
def list_flights():
    """Public flight search (passengers): ?flight_no=&origin=&destination=&date="""
    sql, args = "SELECT * FROM flights WHERE 1=1", []
    for key in ("flight_no", "origin", "destination"):
        if request.args.get(key):
            sql += f" AND {key} = ?"
            args.append(request.args[key].upper())
    if request.args.get("date"):
        sql += " AND departure LIKE ?"
        args.append(request.args["date"] + "%")
    return jsonify(rows(get_db().execute(sql + " ORDER BY priority DESC, departure", args)))


@app.get("/api/flights/<int:fid>")
def get_flight(fid):
    f = get_db().execute("SELECT * FROM flights WHERE id = ?", (fid,)).fetchone()
    return (jsonify(dict(f)), 200) if f else (jsonify(error="Flight not found"), 404)


@app.post("/api/flights")
@require_role("operations")
def create_flight():
    data = request.get_json(force=True)
    missing = [k for k in FLIGHT_FIELDS if not data.get(k)]
    if missing:
        return jsonify(error=f"Missing fields: {', '.join(missing)}"), 400
    db = get_db()
    existing = rows(db.execute("SELECT * FROM flights"))
    conflicts = detect_schedule_conflicts(data, existing)
    if conflicts:
        for c in conflicts:
            db.execute("INSERT INTO conflicts (flight_no, detail, created_at) VALUES (?,?,?)",
                       (data["flight_no"], c, now()))
        db.commit()
        return jsonify(error="Schedule conflict", conflicts=conflicts), 409
    cur = db.execute(
        """INSERT INTO flights (flight_no, origin, destination, departure, arrival, aircraft, gate, priority)
           VALUES (?,?,?,?,?,?,?,?)""",
        (data["flight_no"].upper(), data["origin"].upper(), data["destination"].upper(), data["departure"],
         data["arrival"], data["aircraft"], data.get("gate"), int(data.get("priority", 0))))
    notify(cur.lastrowid, f"New schedule {data['flight_no']} created")
    db.commit()
    return jsonify(id=cur.lastrowid, message="Schedule saved"), 201


@app.put("/api/flights/<int:fid>")
@require_role("operations", "airport_ops")
def update_flight(fid):
    db = get_db()
    current = db.execute("SELECT * FROM flights WHERE id = ?", (fid,)).fetchone()
    if not current:
        return jsonify(error="Flight not found"), 404
    updated = {**dict(current), **request.get_json(force=True), "id": fid}
    conflicts = detect_schedule_conflicts(updated, rows(db.execute("SELECT * FROM flights")))
    if conflicts:
        return jsonify(error="Schedule conflict", conflicts=conflicts), 409
    db.execute("""UPDATE flights SET departure=?, arrival=?, aircraft=?, gate=?, priority=? WHERE id=?""",
               (updated["departure"], updated["arrival"], updated["aircraft"], updated["gate"],
                int(updated["priority"]), fid))
    notify(fid, f"Schedule {updated['flight_no']} updated")
    db.commit()
    return jsonify(message="Schedule updated")


@app.patch("/api/flights/<int:fid>/status")
@require_role("operations", "atc")
def update_status(fid):
    status = request.get_json(force=True).get("status")
    if status not in STATUSES:
        return jsonify(error=f"Status must be one of {sorted(STATUSES)}"), 400
    db = get_db()
    f = db.execute("SELECT flight_no FROM flights WHERE id = ?", (fid,)).fetchone()
    if not f:
        return jsonify(error="Flight not found"), 404
    db.execute("UPDATE flights SET status = ? WHERE id = ?", (status, fid))
    if status in ("Delayed", "Cancelled"):
        notify(fid, f"Flight {f['flight_no']} is {status}")
    db.commit()
    return jsonify(message="Status updated", status=status)


@app.delete("/api/flights/<int:fid>")
@require_role("operations")
def cancel_flight(fid):
    db = get_db()
    if not db.execute("UPDATE flights SET status='Cancelled' WHERE id = ?", (fid,)).rowcount:
        return jsonify(error="Flight not found"), 404
    notify(fid, "Flight cancelled")
    db.commit()
    return jsonify(message="Flight cancelled")


# ---------------------------------------------------------------- crew
@app.get("/api/crew")
@require_role("crew_scheduler", "operations")
def list_crew():
    return jsonify(rows(get_db().execute("SELECT * FROM crew")))


@app.patch("/api/crew/<int:cid>/availability")
@require_role("crew_scheduler")
def set_availability(cid):
    available = 1 if request.get_json(force=True).get("available") else 0
    db = get_db()
    if not db.execute("UPDATE crew SET available = ? WHERE id = ?", (available, cid)).rowcount:
        return jsonify(error="Crew member not found"), 404
    db.commit()
    return jsonify(message="Availability record updated")


@app.post("/api/flights/<int:fid>/crew")
@require_role("crew_scheduler")
def assign_crew(fid):
    data = request.get_json(force=True)
    db = get_db()
    flight = db.execute("SELECT * FROM flights WHERE id = ?", (fid,)).fetchone()
    crew = db.execute("SELECT * FROM crew WHERE id = ?", (data.get("crew_id"),)).fetchone()
    if not flight or not crew:
        return jsonify(error="Flight or crew member not found"), 404
    crew_flights = rows(db.execute(
        """SELECT f.* FROM flights f JOIN crew_assignments a ON a.flight_id = f.id
           WHERE a.crew_id = ? AND f.id != ? AND f.status != 'Cancelled'""", (crew["id"], fid)))
    problems = check_crew_assignment(dict(crew), dict(flight), crew_flights, data.get("aircraft_type"))
    if problems:
        return jsonify(error="Assignment blocked", problems=problems), 409
    db.execute("INSERT OR IGNORE INTO crew_assignments (flight_id, crew_id) VALUES (?,?)", (fid, crew["id"]))
    notify(fid, f"{crew['name']} assigned to {flight['flight_no']}")
    db.commit()
    return jsonify(message="Crew assignment saved"), 201


# ---------------------------------------------------------------- reports & notifications
@app.get("/api/notifications")
def list_notifications():
    return jsonify(rows(get_db().execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 50")))


@app.get("/api/conflicts")
@require_role("operations")
def list_conflicts():
    return jsonify(rows(get_db().execute("SELECT * FROM conflicts ORDER BY id DESC")))


@app.get("/api/reports/schedule")
@require_role("operations", "admin")
def schedule_report():
    db = get_db()
    by_status = rows(db.execute("SELECT status, COUNT(*) AS count FROM flights GROUP BY status"))
    return jsonify(generated_at=now(),
                   total_flights=sum(r["count"] for r in by_status),
                   by_status=by_status,
                   open_conflicts=db.execute("SELECT COUNT(*) FROM conflicts WHERE resolved=0").fetchone()[0],
                   flights=rows(db.execute("SELECT * FROM flights ORDER BY departure")))


# ---------------------------------------------------------------- frontend
@app.get("/")
@app.get("/<path:path>")
def frontend(path="index.html"):
    return send_from_directory(FRONTEND_DIR, path)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
