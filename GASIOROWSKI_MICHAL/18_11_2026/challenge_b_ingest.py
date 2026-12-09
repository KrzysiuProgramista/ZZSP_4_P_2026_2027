import csv
import hashlib
import shutil
import sqlite3
from pathlib import Path

DB_PATH = Path("network_security.db")
CSV_PATH = Path("network_events_sample.csv")
COPY_DB_PATH = Path("network_security_plan_test.db")


def get_connection(db_file: Path) -> sqlite3.Connection:
    # Enable foreign key enforcement on every connection
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def inspect_schema(conn: sqlite3.Connection) -> list[tuple]:
    # Read keys, constraints, triggers, and indexes from sqlite_schema
    return conn.execute(
        """
        SELECT type, name, tbl_name
        FROM sqlite_schema
        WHERE sql IS NOT NULL
        ORDER BY type, name
        """
    ).fetchall()


def load_csv_rows(conn: sqlite3.Connection, csv_file: Path) -> list[tuple]:
    # Map sensor_name from CSV to sensor_id foreign key in sensors table
    sensor_map = dict(
        conn.execute("SELECT sensor_name, sensor_id FROM sensors").fetchall()
    )
    prepared = []
    with csv_file.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            # Build deterministic SHA-256 event_key from source CSV fields
            canonical = "|".join([
                row["timestamp"],
                row["sensor_name"],
                row["src_ip"],
                row["dst_ip"],
                row["src_port"],
                row["dst_port"],
                row["protocol"],
                row["event_type"],
                row["action"],
                row["bytes"],
                row["duration_ms"],
            ])
            event_key = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            sensor_id = sensor_map[row["sensor_name"]]

            # Assemble all 12 columns of network_events
            prepared.append((
                event_key,
                row["timestamp"],
                sensor_id,
                row["src_ip"],
                row["dst_ip"],
                int(row["src_port"]) if row["src_port"] else None,
                int(row["dst_port"]),
                row["protocol"],
                row["event_type"],
                row["action"],
                int(row["bytes"]),
                int(row["duration_ms"]),
            ))
    return prepared


def ingest_idempotent(conn: sqlite3.Connection, rows: list[tuple]) -> int:
    insert_sql = """
    INSERT INTO network_events (
        event_key, timestamp, sensor_id, src_ip, dst_ip,
        src_port, dst_port, protocol, event_type, action,
        bytes, duration_ms
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(event_key) DO NOTHING;
    """
    # Execute batch atomically inside a transaction
    with conn:
        conn.executemany(insert_sql, rows)
    return conn.execute("SELECT COUNT(*) FROM network_events").fetchone()[0]


def test_audit_and_rollback(conn: sqlite3.Connection) -> tuple[list[tuple], int]:
    # Run status update inside an explicit transaction so we can inspect and ROLLBACK
    conn.execute("BEGIN TRANSACTION")
    conn.execute("UPDATE alerts SET status = 'INVESTIGATING' WHERE alert_id = 1")
    history_rows = conn.execute(
        """
        SELECT history_id, alert_id, old_status, new_status
        FROM alert_status_history
        WHERE alert_id = 1
        """
    ).fetchall()
    conn.execute("ROLLBACK")
    remaining_after_rollback = conn.execute(
        "SELECT COUNT(*) FROM alert_status_history"
    ).fetchone()[0]
    return history_rows, remaining_after_rollback


def compare_query_plan(source_db: Path, copy_db: Path) -> tuple[list, list]:
    # Work on a copy of the database so the original DB is untouched
    shutil.copy2(source_db, copy_db)
    query = """
    SELECT event_id, timestamp, dst_port, event_type, action
    FROM network_events
    WHERE src_ip = '198.51.100.66'
      AND timestamp >= '2026-09-18T10:00:00'
      AND timestamp <= '2026-09-18T10:30:00'
    """
    with get_connection(copy_db) as copy_conn:
        with copy_conn:
            copy_conn.execute("DROP INDEX IF EXISTS idx_events_src_time")
        plan_without_idx = copy_conn.execute(f"EXPLAIN QUERY PLAN {query}").fetchall()

        with copy_conn:
            copy_conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_events_src_time ON network_events(src_ip, timestamp)"
            )
        plan_with_idx = copy_conn.execute(f"EXPLAIN QUERY PLAN {query}").fetchall()

    return plan_without_idx, plan_with_idx


if __name__ == "__main__":
    with get_connection(DB_PATH) as conn:
        schema_items = inspect_schema(conn)
        print("SCHEMA_OBJECTS_COUNT:", len(schema_items))
        for item in schema_items:
            print(" ", item)

        batch = load_csv_rows(conn, CSV_PATH)
        count_run_1 = ingest_idempotent(conn, batch)
        count_run_2 = ingest_idempotent(conn, batch)
        print("IDEMPOTENCY_CHECK:", {"run_1": count_run_1, "run_2": count_run_2, "equal": count_run_1 == count_run_2})
        assert count_run_1 == count_run_2

        history_rows, after_rollback = test_audit_and_rollback(conn)
        print("AUDIT_TRIGGER_ROWS_IN_TX:", history_rows)
        print("HISTORY_COUNT_AFTER_ROLLBACK:", after_rollback)
        assert len(history_rows) == 1 and after_rollback == 0

    plan_no_idx, plan_idx = compare_query_plan(DB_PATH, COPY_DB_PATH)
    print("PLAN_WITHOUT_INDEX:", plan_no_idx)
    print("PLAN_WITH_INDEX:", plan_idx)
