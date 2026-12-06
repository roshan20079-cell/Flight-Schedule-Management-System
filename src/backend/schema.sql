-- Flight Schedule Management System - database schema
-- Written in portable SQL: runs on SQLite (demo) and MySQL (production, see report 2.3).

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(30)  NOT NULL   -- admin | operations | crew_scheduler | airport_ops | atc | passenger
);

CREATE TABLE IF NOT EXISTS flights (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_no  VARCHAR(10) NOT NULL,
    origin     VARCHAR(5)  NOT NULL,
    destination VARCHAR(5) NOT NULL,
    departure  VARCHAR(20) NOT NULL,     -- ISO datetime
    arrival    VARCHAR(20) NOT NULL,
    aircraft   VARCHAR(20) NOT NULL,
    gate       VARCHAR(10),
    priority   INTEGER     NOT NULL DEFAULT 0,
    status     VARCHAR(15) NOT NULL DEFAULT 'Scheduled' -- Scheduled|Boarding|Delayed|Cancelled|Departed|Arrived
);

CREATE TABLE IF NOT EXISTS crew (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           VARCHAR(80) NOT NULL,
    role           VARCHAR(30) NOT NULL,          -- Captain | First Officer | Cabin Crew
    qualifications VARCHAR(200) NOT NULL,         -- comma separated aircraft types, e.g. 'A320,B737'
    available      INTEGER NOT NULL DEFAULT 1     -- 0 = on leave
);

CREATE TABLE IF NOT EXISTS crew_assignments (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_id INTEGER NOT NULL REFERENCES flights(id),
    crew_id   INTEGER NOT NULL REFERENCES crew(id),
    UNIQUE (flight_id, crew_id)
);

CREATE TABLE IF NOT EXISTS notifications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_id  INTEGER REFERENCES flights(id),
    message    VARCHAR(255) NOT NULL,
    created_at VARCHAR(20)  NOT NULL
);

CREATE TABLE IF NOT EXISTS conflicts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_no  VARCHAR(10)  NOT NULL,
    detail     VARCHAR(255) NOT NULL,
    resolved   INTEGER NOT NULL DEFAULT 0,
    created_at VARCHAR(20)  NOT NULL
);
