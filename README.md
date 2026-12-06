# ✈ Flight Schedule Management System

**Software Engineering – Project Based Learning (PBL)**
II B.Tech I Sem, Department of CSE · Vasireddy Venkatadri International Technological University · 2026-27
Supervisor: **Mr. B. Avinash**, M.Tech (Ph.D), Assistant Professor

## Team
| Roll No | Name |
|---|---|
| 2025DICBT10197 | Shaik Parvez Roshan (Team Leader) |
| 2025DICBT10207 | Talluru Praneeth Chowdary |
| 2025DICBT10236 | Yarram Shalem Raju |
| 2025DICBT10205 | Talluri Ajay |
| 2025DICBT10171 | Patturi Pradeep Sri Balaji |

## About
Airlines often manage schedules with spreadsheets and paper, which causes calculation errors,
scheduling conflicts and lost records. This web-based system automates **flight schedule creation,
conflict detection, crew scheduling, gate allocation, flight status updates and stakeholder
notifications**, with role-based access for operations, crew scheduling, airport operations, ATC,
passengers and management.

## Repository contents
| Folder | What's inside |
|---|---|
| [`docs/`](docs) | 📄 PBL project report (SRS: Communication → Planning → Modeling → Construction → Testing → Deployment) |
| [`presentation/`](presentation) | 📊 Project presentation (PPT) |
| [`src/backend/`](src/backend) | 🐍 Flask REST API, conflict-detection module, database schema |
| [`src/frontend/`](src/frontend) | 🌐 HTML / Bootstrap / JavaScript dashboard |
| [`api/`](api) | 🔌 API documentation (endpoints, requests, responses) |
| [`tests/`](tests) | ✅ Automated tests mapped to report test cases TC01–TC16 |

## Technology stack
| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 |
| Backend | Python Flask (REST API) |
| Database | SQLite for the prototype · MySQL-compatible schema |
| Testing | pytest (API), Postman / Selenium |
| Version control | Git / GitHub |

## Key features
- 🔐 Login with role-based access control
- 🗓 Create / update / cancel flight schedules
- ⚠ **Conflict detection** – aircraft overlap, minimum turnaround time, gate double-booking
- 👨‍✈️ **Crew scheduling** – qualification match, leave/availability, overlapping duties, 10-hour duty limit
- 🚦 Flight status: Scheduled, Boarding, Delayed, Cancelled, Departed, Arrived
- 🔔 Automatic notifications on delay / cancellation
- 📈 Operational schedule report and priority-flight handling

## Run it locally
```bash
pip install -r requirements.txt
cd src/backend
python app.py
```
Open http://127.0.0.1:5000 and log in with `ops` / `ops123` (demo account; see [API docs](api/API_Documentation.md)).

## Run the tests
```bash
python -m pytest tests -v
```

## Code snippet – conflict detection
```python
def check_gate_conflicts(new, existing):
    """A gate can serve only one flight at a time."""
    return [
        f"Gate {new['gate']} occupied by {f['flight_no']}"
        for f in existing
        if f["status"] != "Cancelled" and f.get("gate") == new["gate"]
        and f["origin"] == new["origin"]
        and overlaps(new["departure"], new["arrival"], f["departure"], f["arrival"])
    ]
```

## AI assistance
AI tools (Claude) were used, as encouraged by the course, to help generate code snippets, the REST API,
tests and documentation from our SRS report. All output was reviewed and tested by the team.
