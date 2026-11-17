"""
Persistence layer. SQLite chosen deliberately over a JSON file dump --
you listed SQL as a skill on your resume with zero project evidence.
This patches that gap directly: real schema, real foreign keys, a real
join query, not just save()/load() into a dict.

If asked "why SQLite and not Postgres/MySQL": zero setup, file-based,
fine for a single-user CLI tool -- but the schema/queries are standard
SQL and would port to Postgres with almost no changes. Say exactly this
if asked; don't pretend SQLite was some deep architectural decision.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "fleet.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS vehicles (
    vehicle_id      TEXT PRIMARY KEY,
    vehicle_type    TEXT NOT NULL CHECK(vehicle_type IN ('Car', 'Truck')),
    model           TEXT NOT NULL,
    mileage         INTEGER NOT NULL DEFAULT 0,
    payload_capacity_kg REAL  -- NULL for cars, populated for trucks
);

CREATE TABLE IF NOT EXISTS technicians (
    technician_id   TEXT PRIMARY KEY,
    name            TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS service_records (
    record_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id           TEXT NOT NULL REFERENCES vehicles(vehicle_id),
    technician_id         TEXT NOT NULL REFERENCES technicians(technician_id),
    service_date          TEXT NOT NULL,
    service_type          TEXT NOT NULL,
    cost                  REAL NOT NULL,
    mileage_at_service    INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_service_vehicle ON service_records(vehicle_id);
CREATE INDEX IF NOT EXISTS idx_service_tech ON service_records(technician_id);
"""


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(SCHEMA)


def upsert_vehicle(vehicle_id: str, vehicle_type: str, model: str,
                    mileage: int, payload_capacity_kg: float | None = None) -> None:
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO vehicles (vehicle_id, vehicle_type, model, mileage, payload_capacity_kg)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(vehicle_id) DO UPDATE SET
                 mileage = excluded.mileage""",
            (vehicle_id, vehicle_type, model, mileage, payload_capacity_kg),
        )


def add_technician(technician_id: str, name: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO technicians (technician_id, name) VALUES (?, ?)",
            (technician_id, name),
        )


def insert_service_record(vehicle_id: str, technician_id: str, service_date: str,
                           service_type: str, cost: float, mileage_at_service: int) -> None:
    """Logs a historical service event.

    Deliberately does NOT touch vehicles.mileage. mileage_at_service is a
    snapshot of the odometer on that past date -- it is very likely LOWER
    than the vehicle's current mileage (the vehicle keeps being driven
    after a service). An earlier version of this function overwrote
    vehicles.mileage with this historical value, which silently rewound
    the odometer backwards every time a service was logged. Current
    mileage is only ever updated via add_mileage()/odometer readings,
    never inferred from service history -- these are two different
    concerns and conflating them was the actual bug.
    """
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO service_records
               (vehicle_id, technician_id, service_date, service_type, cost, mileage_at_service)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (vehicle_id, technician_id, service_date, service_type, cost, mileage_at_service),
        )


# ---- The "deliberately non-trivial" query interviewers will ask you to explain ----
OVERDUE_VEHICLES_WITH_TECH_LOAD = """
WITH last_service AS (
    SELECT vehicle_id, MAX(mileage_at_service) AS last_service_mileage
    FROM service_records
    GROUP BY vehicle_id
),
tech_load AS (
    SELECT technician_id, COUNT(*) AS jobs_handled
    FROM service_records
    GROUP BY technician_id
)
SELECT
    v.vehicle_id,
    v.model,
    v.mileage,
    COALESCE(ls.last_service_mileage, 0) AS last_service_mileage,
    v.mileage - COALESCE(ls.last_service_mileage, 0) AS miles_since_service,
    CASE v.vehicle_type
        WHEN 'Truck' THEN 5000
        ELSE 8000
    END AS service_interval
FROM vehicles v
LEFT JOIN last_service ls ON v.vehicle_id = ls.vehicle_id
WHERE (v.mileage - COALESCE(ls.last_service_mileage, 0)) >=
      CASE v.vehicle_type WHEN 'Truck' THEN 5000 ELSE 8000 END
ORDER BY miles_since_service DESC;
"""


def get_overdue_vehicles() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(OVERDUE_VEHICLES_WITH_TECH_LOAD).fetchall()


def get_technician_workload() -> list[sqlite3.Row]:
    """Separate, simpler query -- kept apart from the overdue query
    deliberately. If asked 'why not one giant join', the honest answer:
    combining them would multiply rows in a way that inflates counts
    (classic fan-out join bug). Know this answer; it's a real gotcha,
    not a made-up one, and naming it shows you understand join semantics
    rather than just writing SQL that happens to run."""
    with get_connection() as conn:
        return conn.execute(
            """SELECT t.technician_id, t.name, COUNT(sr.record_id) AS jobs_handled,
                      COALESCE(SUM(sr.cost), 0) AS total_revenue_handled
               FROM technicians t
               LEFT JOIN service_records sr ON t.technician_id = sr.technician_id
               GROUP BY t.technician_id
               ORDER BY jobs_handled DESC"""
        ).fetchall()
