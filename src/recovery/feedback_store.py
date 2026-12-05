import sqlite3
from pathlib import Path

from src.recovery.feedback_models import QAFeedback


def initialise_feedback_store(
    db_path: str | Path,
) -> None:
    """Create the QA feedback table if it does not exist."""

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS qa_feedback (
                feedback_id TEXT PRIMARY KEY,
                scenario_id TEXT NOT NULL,
                actual_failure_category TEXT NOT NULL,
                actual_finding TEXT NOT NULL,
                action_taken TEXT NOT NULL,
                qa_outcome TEXT NOT NULL,
                corrected_ai_category TEXT,
                reviewer TEXT NOT NULL,
                feedback_notes TEXT,
                created_at TEXT NOT NULL
            )
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_qa_feedback_scenario
            ON qa_feedback (scenario_id)
            """
        )


def save_qa_feedback(
    feedback: QAFeedback,
    db_path: str | Path = "data/recovery_approvals.db",
) -> QAFeedback:
    """Persist QA feedback in SQLite."""

    initialise_feedback_store(db_path)

    try:
        with sqlite3.connect(db_path) as connection:
            connection.execute(
                """
                INSERT INTO qa_feedback (
                    feedback_id,
                    scenario_id,
                    actual_failure_category,
                    actual_finding,
                    action_taken,
                    qa_outcome,
                    corrected_ai_category,
                    reviewer,
                    feedback_notes,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    feedback.feedback_id,
                    feedback.scenario_id,
                    feedback.actual_failure_category,
                    feedback.actual_finding,
                    feedback.action_taken,
                    feedback.qa_outcome.value,
                    feedback.corrected_ai_category,
                    feedback.reviewer,
                    feedback.feedback_notes,
                    feedback.created_at.isoformat(),
                ),
            )

    except sqlite3.IntegrityError as exc:
        raise ValueError(
            f"Feedback ID {feedback.feedback_id} already exists."
        ) from exc

    return feedback


def get_feedback_by_scenario(
    scenario_id: str,
    db_path: str | Path = "data/recovery_approvals.db",
) -> list[QAFeedback]:
    """Retrieve all feedback records for a scenario."""

    db_path = Path(db_path)

    if not db_path.exists():
        return []

    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            """
            SELECT *
            FROM qa_feedback
            WHERE scenario_id = ?
            ORDER BY created_at
            """,
            (scenario_id,),
        ).fetchall()

    return [
        QAFeedback.model_validate(dict(row))
        for row in rows
    ]


def get_all_feedback(
    db_path: str | Path = "data/recovery_approvals.db",
) -> list[QAFeedback]:
    """Retrieve all saved QA feedback records."""

    db_path = Path(db_path)

    if not db_path.exists():
        return []

    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            """
            SELECT *
            FROM qa_feedback
            ORDER BY created_at
            """
        ).fetchall()

    return [
        QAFeedback.model_validate(dict(row))
        for row in rows
    ]
