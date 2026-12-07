import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIR / "feedback.db"


def get_connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def create_tables():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS investigation_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                execution_id TEXT NOT NULL,
                scenario_id TEXT NOT NULL,
                application TEXT NOT NULL,
                application_version TEXT,

                ai_predicted_category TEXT,
                human_corrected_category TEXT,

                human_reviewed INTEGER DEFAULT 0,
                review_notes TEXT,

                ai_recommendation TEXT,
                human_decision TEXT,

                rerun_outcome TEXT,

                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_feedback_scenario
            ON investigation_feedback(scenario_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_feedback_application
            ON investigation_feedback(application, application_version)
        """)

    print("Feedback database and tables created successfully.")
    print("Database location:", DATABASE_PATH)

def save_feedback(
    execution_id: str,
    scenario_id: str,
    application: str,
    application_version: str | None = None,
    ai_predicted_category: str | None = None,
    human_corrected_category: str | None = None,
    human_reviewed: bool = False,
    review_notes: str | None = None,
    ai_recommendation: str | None = None,
    human_decision: str | None = None,
    rerun_outcome: str | None = None,
):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO investigation_feedback (
                execution_id,
                scenario_id,
                application,
                application_version,
                ai_predicted_category,
                human_corrected_category,
                human_reviewed,
                review_notes,
                ai_recommendation,
                human_decision,
                rerun_outcome
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                execution_id,
                scenario_id,
                application,
                application_version,
                ai_predicted_category,
                human_corrected_category,
                int(human_reviewed),
                review_notes,
                ai_recommendation,
                human_decision,
                rerun_outcome,
            ),
        )

        return cursor.lastrowid


def get_feedback_by_scenario(scenario_id: str):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM investigation_feedback
            WHERE scenario_id = ?
            ORDER BY created_at DESC
            """,
            (scenario_id,),
        ).fetchall()

        return [dict(row) for row in rows]



def get_reviewed_feedback(
    application: str,
    application_version: str | None = None,
):
    query = """
        SELECT *
        FROM (
            SELECT *,
                   ROW_NUMBER() OVER (
                       PARTITION BY scenario_id
                       ORDER BY created_at DESC, id DESC
                   ) AS row_num
            FROM investigation_feedback
            WHERE application = ?
              AND human_reviewed = 1
              AND human_corrected_category IS NOT NULL
    """

    parameters = [application]

    if application_version:
        query += " AND application_version = ?"
        parameters.append(application_version)

    query += """
        )
        WHERE row_num = 1
        ORDER BY created_at DESC, id DESC
    """

    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":
    create_tables()