import json
import sqlite3

from contextlib import contextmanager
from datetime import datetime, timezone

from app.config import DATABASE_PATH, INCIDENT_DIR
from app.investigator import load_incident


def utc_now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def transaction():

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30,
    )

    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")

        yield connection

        connection.commit()

    except BaseException:
        connection.rollback()
        raise

    finally:
        connection.close()


def write_event(
    connection,
    incident_id,
    event,
    details=None,
):

    connection.execute(
        """
        INSERT INTO audit_events (
            incident_id,
            event,
            details,
            created_at
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            incident_id,
            event,
            json.dumps(details or {}),
            utc_now(),
        ),
    )


def initialize_database():

    with transaction() as connection:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                service TEXT NOT NULL,
                severity TEXT DEFAULT 'UNKNOWN',
                status TEXT NOT NULL DEFAULT 'OPEN',
                investigation TEXT,
                proposal TEXT,
                approval TEXT,
                recovery TEXT,
                updated_at TEXT NOT NULL
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                event TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL,

                FOREIGN KEY (incident_id)
                REFERENCES incidents(incident_id)
            )
            """
        )

        for path in sorted(
            INCIDENT_DIR.glob("INC-*.json")
        ):

            incident = load_incident(path.stem)

            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO incidents (
                    incident_id,
                    title,
                    service,
                    status,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    incident.incident_id,
                    incident.title,
                    incident.affected_services[0],
                    "OPEN",
                    utc_now(),
                ),
            )

            if cursor.rowcount:

                write_event(
                    connection,
                    incident.incident_id,
                    "INCIDENT_CREATED",
                )


def decode_incident(row):

    if row is None:
        raise LookupError("Incident not found")

    result = dict(row)

    for field in [
        "investigation",
        "proposal",
        "approval",
        "recovery",
    ]:

        if result[field]:
            result[field] = json.loads(
                result[field]
            )

    return result


def get_incident(incident_id):

    with transaction() as connection:

        row = connection.execute(
            """
            SELECT * FROM incidents
            WHERE incident_id = ?
            """,
            (incident_id,),
        ).fetchone()

        return decode_incident(row)


def list_incidents():

    with transaction() as connection:

        rows = connection.execute(
            """
            SELECT
                incident_id,
                title,
                service,
                severity,
                status,
                updated_at
            FROM incidents
            ORDER BY incident_id
            """
        ).fetchall()

        return [dict(row) for row in rows]


def get_audit_events(incident_id):

    with transaction() as connection:

        rows = connection.execute(
            """
            SELECT * FROM audit_events
            WHERE incident_id = ?
            ORDER BY id
            """,
            (incident_id,),
        ).fetchall()

        return [
            {
                **dict(row),
                "details": json.loads(
                    row["details"]
                ),
            }
            for row in rows
        ]


def transition(
    incident_id,
    expected_status,
    new_status,
    event,
    details=None,
    **fields,
):

    allowed_fields = {
        "severity",
        "investigation",
        "proposal",
        "approval",
        "recovery",
    }

    if not set(fields).issubset(allowed_fields):
        raise ValueError("Invalid update fields")

    updates = {
        "status": new_status,
        "updated_at": utc_now(),
    }

    for key, value in fields.items():

        updates[key] = (
            json.dumps(value)
            if isinstance(value, dict)
            else value
        )

    assignments = ", ".join(
        f"{key} = ?" for key in updates
    )

    with transaction() as connection:

        cursor = connection.execute(
            f"""
            UPDATE incidents
            SET {assignments}
            WHERE incident_id = ?
            AND status = ?
            """,
            (
                *updates.values(),
                incident_id,
                expected_status,
            ),
        )

        if cursor.rowcount != 1:

            raise ValueError(
                "Invalid incident state transition"
            )

        write_event(
            connection,
            incident_id,
            event,
            details,
        )

    return get_incident(incident_id)