# REST API – Flight Schedule Management System

Base URL: `http://127.0.0.1:5000/api`
Format: JSON. Protected endpoints need the header `Authorization: Bearer <token>` from `/auth/login`.
`admin` can access every protected endpoint.

| Method | Endpoint | Role | Purpose |
|---|---|---|---|
| POST | `/auth/login` | public | Log in, returns `token` and `role` |
| GET | `/flights` | public | Search flights (`?flight_no=&origin=&destination=&date=YYYY-MM-DD`) |
| GET | `/flights/{id}` | public | Flight details |
| POST | `/flights` | operations | Create schedule (runs conflict detection) |
| PUT | `/flights/{id}` | operations, airport_ops | Update times / aircraft / gate / priority |
| PATCH | `/flights/{id}/status` | operations, atc | Set status: Scheduled, Boarding, Delayed, Cancelled, Departed, Arrived |
| DELETE | `/flights/{id}` | operations | Cancel a flight |
| GET | `/crew` | crew_scheduler, operations | List crew |
| PATCH | `/crew/{id}/availability` | crew_scheduler | Mark leave / available |
| POST | `/flights/{id}/crew` | crew_scheduler | Assign crew (qualification, leave, overlap, duty-time checks) |
| GET | `/conflicts` | operations | Recorded schedule conflicts |
| GET | `/notifications` | public | Latest stakeholder / passenger notifications |
| GET | `/reports/schedule` | operations | Operational schedule report |

## Status codes
`200` OK · `201` Created · `400` Invalid input · `401` Not logged in / wrong password · `403` Role not allowed · `404` Not found · `409` Conflict detected

## Examples

### Login
```http
POST /api/auth/login
{"username": "ops", "password": "ops123"}
```
```json
{"token": "3f9c...", "role": "operations"}
```

### Create a schedule
```http
POST /api/flights
Authorization: Bearer 3f9c...
{"flight_no": "AI202", "origin": "VGA", "destination": "HYD",
 "departure": "2026-12-10T12:00", "arrival": "2026-12-10T13:15",
 "aircraft": "VT-XYZ", "gate": "G2", "priority": 0}
```
`201` → `{"id": 2, "message": "Schedule saved"}`

Conflict → `409`
```json
{"error": "Schedule conflict",
 "conflicts": ["Aircraft VT-ABC already scheduled on AI101", "Gate G1 occupied by AI101"]}
```

### Assign crew
```http
POST /api/flights/1/crew
{"crew_id": 1, "aircraft_type": "A320"}
```
Blocked → `409`
```json
{"error": "Assignment blocked", "problems": ["Capt. R. Sharma would exceed 10h duty limit"]}
```

### Update status
```http
PATCH /api/flights/1/status
{"status": "Delayed"}
```
A `Delayed` or `Cancelled` status creates a notification automatically.

## Demo accounts (prototype seed data only)
| Username | Password | Role |
|---|---|---|
| admin | admin123 | admin |
| ops | ops123 | operations |
| crew | crew123 | crew_scheduler |
| airport | airport123 | airport_ops |
| atc | atc123 | atc |

## Testing with Postman / curl
```bash
curl -X POST http://127.0.0.1:5000/api/auth/login -H "Content-Type: application/json" -d "{\"username\":\"ops\",\"password\":\"ops123\"}"
curl http://127.0.0.1:5000/api/flights?origin=VGA
```

## External APIs / libraries used
- **Flask** – REST framework · **Werkzeug** – password hashing · **SQLite / MySQL** – storage
- **Bootstrap 5 (CDN)** – UI · **pytest** – automated tests
