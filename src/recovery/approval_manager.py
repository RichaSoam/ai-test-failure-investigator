
import sqlite3
from pathlib import Path
from uuid import uuid4

from src.recovery.approval_models import HumanApprovalRecord
from src.recovery.safety_policy import (
    SafetyEvaluation,
    SafetyStatus,
)

from src.recovery.recovery_models import (
    ApprovalStatus,
    RecoveryAction,
    RecoveryRecommendation,
)

def initialise_approval_store(db_path: str | Path) -> None:
    """Create the SQLite approval table if it does not exist."""

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS human_approvals (
                approval_id TEXT PRIMARY KEY,
                scenario_id TEXT NOT NULL UNIQUE,
                recovery_action TEXT NOT NULL,
                decision TEXT NOT NULL,
                reviewer TEXT NOT NULL,
                reason TEXT NOT NULL,
                safety_status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

def is_human_approval_allowed(
    recommendation: RecoveryRecommendation,
    safety_evaluation: SafetyEvaluation,
) -> bool:
    """Determine whether a recommendation can receive human approval."""

    if recommendation.approval_status != ApprovalStatus.PENDING:
        return False

    if recommendation.scenario_id != safety_evaluation.scenario_id:
        return False

    if recommendation.recovery_action != safety_evaluation.recovery_action:
        return False

    # Retry approval must always pass the deterministic safety policy.
    if recommendation.recovery_action == RecoveryAction.RETRY_ONCE:
        return (
            safety_evaluation.safety_status
            == SafetyStatus.SAFE_TO_REQUEST_APPROVAL
            and safety_evaluation.allowed_for_approval
        )

    # No-action recommendations must never be approved.
    if recommendation.recovery_action == RecoveryAction.NO_ACTION:
        return False

    # Non-retry recommendations can be approved as recommendations
    # for human investigation/review, not as execution authorization.
    return safety_evaluation.safety_status == SafetyStatus.NOT_APPLICABLE        

def record_human_decision(
    recommendation: RecoveryRecommendation,
    safety_evaluation: SafetyEvaluation,
    decision: ApprovalStatus,
    reviewer: str,
    reason: str,
    db_path: str | Path = "data/recovery_approvals.db",
) -> HumanApprovalRecord:
    """
    Record a human approval or rejection.

    Approval is permitted only when the safety policy allows it.
    Rejection is permitted even when safety checks are blocked.
    """

    if decision == ApprovalStatus.PENDING:
        raise ValueError("A human decision must be approved or rejected.")

    if not reviewer.strip():
        raise ValueError("Reviewer name is required.")

    if not reason.strip():
        raise ValueError("A decision reason is required.")

    if recommendation.scenario_id != safety_evaluation.scenario_id:
        raise ValueError("Recommendation and safety evaluation scenario IDs do not match.")

    if recommendation.recovery_action != safety_evaluation.recovery_action:
        raise ValueError("Recommendation and safety evaluation actions do not match.")

    if recommendation.approval_status != ApprovalStatus.PENDING:
        raise ValueError("This recommendation already has a decision.")

    if decision == ApprovalStatus.APPROVED:
        if not is_human_approval_allowed(
            recommendation,
            safety_evaluation,
        ):
            raise ValueError(
                "Cannot approve: recommendation is not eligible "
                "for human approval under the approval policy."
            )


    record = HumanApprovalRecord(
        approval_id=str(uuid4()),
        scenario_id=recommendation.scenario_id,
        recovery_action=recommendation.recovery_action,
        decision=decision,
        reviewer=reviewer.strip(),
        reason=reason.strip(),
        safety_status=safety_evaluation.safety_status,
    )

    initialise_approval_store(db_path)

    try:
        with sqlite3.connect(db_path) as connection:
            connection.execute(
                """
                INSERT INTO human_approvals (
                    approval_id,
                    scenario_id,
                    recovery_action,
                    decision,
                    reviewer,
                    reason,
                    safety_status,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.approval_id,
                    record.scenario_id,
                    record.recovery_action.value,
                    record.decision.value,
                    record.reviewer,
                    record.reason,
                    record.safety_status.value,
                    record.created_at.isoformat(),
                ),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError(
            f"A decision has already been recorded for {recommendation.scenario_id}."
        ) from exc

    # Keep the in-memory recommendation consistent with the saved decision.
    recommendation.approval_status = decision
    recommendation.approved_by = record.reviewer
    recommendation.approval_reason = record.reason

    return record


def get_human_decision(
    scenario_id: str,
    db_path: str | Path = "data/recovery_approvals.db",
) -> HumanApprovalRecord | None:
    """Retrieve a saved human decision by scenario ID."""

    db_path = Path(db_path)

    if not db_path.exists():
        return None

    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """
            SELECT *
            FROM human_approvals
            WHERE scenario_id = ?
            """,
            (scenario_id,),
        ).fetchone()

    if row is None:
        return None

    return HumanApprovalRecord(
        approval_id=row["approval_id"],
        scenario_id=row["scenario_id"],
        recovery_action=row["recovery_action"],
        decision=row["decision"],
        reviewer=row["reviewer"],
        reason=row["reason"],
        safety_status=row["safety_status"],
        created_at=row["created_at"],
    )
