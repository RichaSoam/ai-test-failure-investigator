
import json
import sqlite3
from pathlib import Path

from src.recovery.execution_models import RecoveryExecutionRecord


def initialise_execution_store(db_path: str | Path) -> None:
    """Create the execution audit table if it does not exist."""

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS recovery_executions (
                execution_id TEXT PRIMARY KEY,
                scenario_id TEXT NOT NULL,
                approval_id TEXT NOT NULL,
                recovery_action TEXT NOT NULL,
                execution_mode TEXT NOT NULL,
                execution_status TEXT NOT NULL,
                attempt_number INTEGER NOT NULL,
                max_attempts INTEGER NOT NULL,
                message TEXT NOT NULL,
                blocking_reasons TEXT NOT NULL,
                requested_at TEXT NOT NULL,
                completed_at TEXT
            )
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_execution_scenario
            ON recovery_executions(scenario_id)
            """
        )


def save_execution_record(
    record: RecoveryExecutionRecord,
    db_path: str | Path = "data/recovery_executions.db",
) -> None:
    """Persist an execution record in the audit database."""

    initialise_execution_store(db_path)

    with sqlite3.connect(db_path) as connection:
        try:
            connection.execute(
                """
                INSERT INTO recovery_executions (
                    execution_id,
                    scenario_id,
                    approval_id,
                    recovery_action,
                    execution_mode,
                    execution_status,
                    attempt_number,
                    max_attempts,
                    message,
                    blocking_reasons,
                    requested_at,
                    completed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.execution_id,
                    record.scenario_id,
                    record.approval_id,
                    record.recovery_action.value,
                    record.execution_mode.value,
                    record.execution_status.value,
                    record.attempt_number,
                    record.max_attempts,
                    record.message,
                    json.dumps(record.blocking_reasons),
                    record.requested_at.isoformat(),
                    (
                        record.completed_at.isoformat()
                        if record.completed_at
                        else None
                    ),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                f"Execution record already exists: {record.execution_id}"
            ) from exc


def get_execution_by_id(
    execution_id: str,
    db_path: str | Path = "data/recovery_executions.db",
) -> RecoveryExecutionRecord | None:
    """Retrieve an execution record by execution ID."""

    db_path = Path(db_path)

    if not db_path.exists():
        return None

    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """
            SELECT *
            FROM recovery_executions
            WHERE execution_id = ?
            """,
            (execution_id,),
        ).fetchone()

    if row is None:
        return None

    return RecoveryExecutionRecord(
        execution_id=row["execution_id"],
        scenario_id=row["scenario_id"],
        approval_id=row["approval_id"],
        recovery_action=row["recovery_action"],
        execution_mode=row["execution_mode"],
        execution_status=row["execution_status"],
        attempt_number=row["attempt_number"],
        max_attempts=row["max_attempts"],
        message=row["message"],
        blocking_reasons=json.loads(row["blocking_reasons"]),
        requested_at=row["requested_at"],
        completed_at=row["completed_at"],
    )


def get_executions_by_scenario(
    scenario_id: str,
    db_path: str | Path = "data/recovery_executions.db",
) -> list[RecoveryExecutionRecord]:
    """Retrieve all execution records for a scenario."""

    db_path = Path(db_path)

    if not db_path.exists():
        return []

    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT *
            FROM recovery_executions
            WHERE scenario_id = ?
            ORDER BY requested_at DESC
            """,
            (scenario_id,),
        ).fetchall()

    return [
        RecoveryExecutionRecord(
            execution_id=row["execution_id"],
            scenario_id=row["scenario_id"],
            approval_id=row["approval_id"],
            recovery_action=row["recovery_action"],
            execution_mode=row["execution_mode"],
            execution_status=row["execution_status"],
            attempt_number=row["attempt_number"],
            max_attempts=row["max_attempts"],
            message=row["message"],
            blocking_reasons=json.loads(row["blocking_reasons"]),
            requested_at=row["requested_at"],
            completed_at=row["completed_at"],
        )
        for row in rows
    ]
