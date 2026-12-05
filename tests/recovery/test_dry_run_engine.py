from src.recovery.execution_store import get_execution_by_id
from src.recovery.approval_models import HumanApprovalRecord
from src.recovery.dry_run_engine import execute_dry_run
from src.recovery.execution_models import ExecutionStatus
from src.recovery.recovery_models import (
    ApprovalStatus,
    RecoveryAction,
    RecoveryEligibility,
    RecoveryRecommendation,
)
from src.recovery.safety_policy import (
    SafetyContext,
    SafetyEvaluation,
    SafetyStatus,
)


def make_recommendation(
    action=RecoveryAction.INVESTIGATE_APPLICATION_DEFECT,
    status=ApprovalStatus.APPROVED,
):
    return RecoveryRecommendation(
        scenario_id="TEST-DRY-001",
        scenario_name="Dry-run test",
        predicted_category="application_defect",
        recovery_action=action,
        reason="Testing dry-run execution",
        retry_eligibility=RecoveryEligibility.NOT_ELIGIBLE,
        investigation_status="likely_cause_identified",
        approval_status=status,
    )


def make_approval(
    action=RecoveryAction.INVESTIGATE_APPLICATION_DEFECT,
    decision=ApprovalStatus.APPROVED,
    safety_status=SafetyStatus.NOT_APPLICABLE,
):
    return HumanApprovalRecord(
        approval_id="APPROVAL-DRY-001",
        scenario_id="TEST-DRY-001",
        recovery_action=action,
        decision=decision,
        reviewer="QA Reviewer",
        reason="Approved for dry-run",
        safety_status=safety_status,
    )


def make_safety(
    action=RecoveryAction.INVESTIGATE_APPLICATION_DEFECT,
    status=SafetyStatus.NOT_APPLICABLE,
    allowed=False,
):
    return SafetyEvaluation(
        scenario_id="TEST-DRY-001",
        recovery_action=action,
        safety_status=status,
        allowed_for_approval=allowed,
    )


def test_approved_investigation_is_simulated(tmp_path):
    record = execute_dry_run(
        recommendation=make_recommendation(),
        approval_record=make_approval(),
        safety_evaluation=make_safety(),
        db_path=tmp_path / "test_executions.db",
    )

    assert record.execution_status == ExecutionStatus.SIMULATED
    assert record.blocking_reasons == []
    assert record.completed_at is not None
    assert "No recovery action was executed" in record.message


def test_rejected_action_is_blocked(tmp_path):
    record = execute_dry_run(
        recommendation=make_recommendation(),
        approval_record=make_approval(
            decision=ApprovalStatus.REJECTED
        ),
        safety_evaluation=make_safety(),
        db_path=tmp_path / "test_executions.db",
    )

    assert record.execution_status == ExecutionStatus.BLOCKED
    assert record.blocking_reasons


def test_pending_recommendation_is_blocked(tmp_path):
    record = execute_dry_run(
        recommendation=make_recommendation(
            status=ApprovalStatus.PENDING
        ),
        approval_record=make_approval(),
        safety_evaluation=make_safety(),
        db_path=tmp_path / "test_executions.db",
    )

    assert record.execution_status == ExecutionStatus.BLOCKED


def test_retry_without_safety_context_is_blocked(tmp_path):
    action = RecoveryAction.RETRY_ONCE

    recommendation = make_recommendation(action)
    recommendation.predicted_category = "synchronization"
    recommendation.retry_eligibility = RecoveryEligibility.ELIGIBLE

    record = execute_dry_run(
        recommendation=recommendation,
        approval_record=make_approval(
            action=action,
            safety_status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
        ),
        safety_evaluation=make_safety(
            action=action,
            status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
            allowed=True,
        ),
        db_path=tmp_path / "test_executions.db",
    )

    assert record.execution_status == ExecutionStatus.BLOCKED
    assert any(
        "Current safety context is required" in reason
        for reason in record.blocking_reasons
    )


def test_retry_with_valid_safety_context_is_simulated(tmp_path):
    action = RecoveryAction.RETRY_ONCE

    recommendation = make_recommendation(action)
    recommendation.predicted_category = "synchronization"
    recommendation.retry_eligibility = RecoveryEligibility.ELIGIBLE
    recommendation.max_retries = 1

    context = SafetyContext(
        environment_healthy=True,
        safe_to_repeat=True,
        current_retry_count=0,
    )

    record = execute_dry_run(
        recommendation=recommendation,
        approval_record=make_approval(
            action=action,
            safety_status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
        ),
        safety_evaluation=make_safety(
            action=action,
            status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
            allowed=True,
        ),
        safety_context=context,
        db_path=tmp_path / "test_executions.db",
    )

    assert record.execution_status == ExecutionStatus.SIMULATED
    assert record.blocking_reasons == []


def test_no_action_is_blocked(tmp_path):
    action = RecoveryAction.NO_ACTION

    record = execute_dry_run(
        recommendation=make_recommendation(action),
        approval_record=make_approval(action),
        safety_evaluation=make_safety(action),
        db_path=tmp_path / "test_executions.db",
    )

    assert record.execution_status == ExecutionStatus.BLOCKED


def test_execution_record_contains_approval_reference(tmp_path):
    record = execute_dry_run(
        recommendation=make_recommendation(),
        approval_record=make_approval(),
        safety_evaluation=make_safety(),
        db_path=tmp_path / "test_executions.db",
    )

    assert record.approval_id == "APPROVAL-DRY-001"
    assert record.scenario_id == "TEST-DRY-001"

def test_dry_run_automatically_saves_execution(tmp_path):
    db_path = tmp_path / "test_executions.db"

    record = execute_dry_run(
        recommendation=make_recommendation(),
        approval_record=make_approval(),
        safety_evaluation=make_safety(),
        db_path=db_path,
    )

    saved_record = get_execution_by_id(
        record.execution_id,
        db_path,
    )

    assert saved_record is not None
    assert saved_record.execution_id == record.execution_id
    assert saved_record.execution_status == ExecutionStatus.SIMULATED
    assert saved_record.approval_id == "APPROVAL-DRY-001"