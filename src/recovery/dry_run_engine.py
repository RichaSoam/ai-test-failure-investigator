
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from src.recovery.approval_models import HumanApprovalRecord
from src.recovery.execution_models import (
    ExecutionMode,
    ExecutionStatus,
    RecoveryExecutionRecord,
)
from src.recovery.execution_store import save_execution_record
from src.recovery.execution_validator import validate_execution_request
from src.recovery.recovery_models import RecoveryRecommendation
from src.recovery.safety_policy import SafetyContext, SafetyEvaluation


def execute_dry_run(
    recommendation: RecoveryRecommendation,
    approval_record: HumanApprovalRecord,
    safety_evaluation: SafetyEvaluation,
    safety_context: SafetyContext | None = None,
    db_path: str | Path = "data/recovery_executions.db",
) -> RecoveryExecutionRecord:
    """
    Validate and simulate an approved recovery action.

    Every simulated or blocked execution is automatically saved.
    No Cucumber tests, shell commands, or application changes occur.
    """

    validation = validate_execution_request(
        recommendation=recommendation,
        approval_record=approval_record,
        safety_evaluation=safety_evaluation,
        execution_mode=ExecutionMode.DRY_RUN,
        safety_context=safety_context,
    )

    execution_record = RecoveryExecutionRecord(
        execution_id=str(uuid4()),
        scenario_id=recommendation.scenario_id,
        approval_id=approval_record.approval_id,
        recovery_action=recommendation.recovery_action,
        execution_mode=ExecutionMode.DRY_RUN,
        execution_status=(
            ExecutionStatus.SIMULATED
            if validation.allowed
            else ExecutionStatus.BLOCKED
        ),
        attempt_number=1,
        max_attempts=1,
        message=(
            "Dry-run simulation completed. No recovery action was executed."
            if validation.allowed
            else "Dry-run blocked. Execution eligibility checks did not pass."
        ),
        blocking_reasons=validation.blocking_reasons,
        completed_at=datetime.now(timezone.utc),
    )

    # Automatically persist every execution result.
    save_execution_record(
        execution_record,
        db_path=db_path,
    )

    return execution_record
