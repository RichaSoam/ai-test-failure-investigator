
import pytest

from src.recovery.approval_models import HumanApprovalRecord
from src.recovery.execution_models import ExecutionMode
from src.recovery.execution_validator import validate_execution_request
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
    approval_status=ApprovalStatus.APPROVED,
):
    return RecoveryRecommendation(
        scenario_id="TEST-EXEC-001",
        scenario_name="Execution validation test",
        predicted_category="application_defect",
        recovery_action=action,
        reason="Testing execution validation",
        retry_eligibility=RecoveryEligibility.NOT_ELIGIBLE,
        investigation_status="likely_cause_identified",
        approval_status=approval_status,
    )


def make_approval(
    action=RecoveryAction.INVESTIGATE_APPLICATION_DEFECT,
    decision=ApprovalStatus.APPROVED,
    safety_status=SafetyStatus.NOT_APPLICABLE,
):
    return HumanApprovalRecord(
        approval_id="APPROVAL-001",
        scenario_id="TEST-EXEC-001",
        recovery_action=action,
        decision=decision,
        reviewer="QA Reviewer",
        reason="Approved for investigation",
        safety_status=safety_status,
    )


def make_safety_evaluation(
    action=RecoveryAction.INVESTIGATE_APPLICATION_DEFECT,
    status=SafetyStatus.NOT_APPLICABLE,
    allowed=False,
):
    return SafetyEvaluation(
        scenario_id="TEST-EXEC-001",
        recovery_action=action,
        safety_status=status,
        allowed_for_approval=allowed,
    )


def test_approved_investigation_can_enter_dry_run():
    result = validate_execution_request(
        recommendation=make_recommendation(),
        approval_record=make_approval(),
        safety_evaluation=make_safety_evaluation(),
    )

    assert result.allowed is True
    assert result.blocking_reasons == []


def test_rejected_approval_is_blocked():
    result = validate_execution_request(
        recommendation=make_recommendation(),
        approval_record=make_approval(
            decision=ApprovalStatus.REJECTED
        ),
        safety_evaluation=make_safety_evaluation(),
    )

    assert result.allowed is False
    assert "No approved human decision was found." in result.blocking_reasons


def test_pending_recommendation_is_blocked():
    result = validate_execution_request(
        recommendation=make_recommendation(
            approval_status=ApprovalStatus.PENDING
        ),
        approval_record=make_approval(),
        safety_evaluation=make_safety_evaluation(),
    )

    assert result.allowed is False


def test_mismatched_scenario_approval_is_blocked():
    approval = make_approval()
    approval.scenario_id = "DIFFERENT-SCENARIO"

    result = validate_execution_request(
        recommendation=make_recommendation(),
        approval_record=approval,
        safety_evaluation=make_safety_evaluation(),
    )

    assert result.allowed is False
    assert any(
        "scenario IDs do not match" in reason
        for reason in result.blocking_reasons
    )


def test_live_execution_is_blocked():
    result = validate_execution_request(
        recommendation=make_recommendation(),
        approval_record=make_approval(),
        safety_evaluation=make_safety_evaluation(),
        execution_mode=ExecutionMode.LIVE,
    )

    assert result.allowed is False
    assert any(
        "Live execution is disabled" in reason
        for reason in result.blocking_reasons
    )


def test_retry_without_safety_context_is_blocked():
    action = RecoveryAction.RETRY_ONCE

    recommendation = make_recommendation(
        action=action
    )
    recommendation.predicted_category = "synchronization"
    recommendation.retry_eligibility = RecoveryEligibility.ELIGIBLE

    result = validate_execution_request(
        recommendation=recommendation,
        approval_record=make_approval(
            action=action,
            safety_status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
        ),
        safety_evaluation=make_safety_evaluation(
            action=action,
            status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
            allowed=True,
        ),
    )

    assert result.allowed is False
    assert "Current safety context is required before retry." in result.blocking_reasons


def test_retry_with_reached_limit_is_blocked():
    action = RecoveryAction.RETRY_ONCE

    recommendation = make_recommendation(action=action)
    recommendation.predicted_category = "synchronization"
    recommendation.retry_eligibility = RecoveryEligibility.ELIGIBLE
    recommendation.max_retries = 1

    context = SafetyContext(
        environment_healthy=True,
        safe_to_repeat=True,
        current_retry_count=1,
    )

    result = validate_execution_request(
        recommendation=recommendation,
        approval_record=make_approval(
            action=action,
            safety_status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
        ),
        safety_evaluation=make_safety_evaluation(
            action=action,
            status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
            allowed=True,
        ),
        safety_context=context,
    )

    assert result.allowed is False
    assert "Maximum retry count has been reached." in result.blocking_reasons


def test_retry_with_healthy_context_can_enter_dry_run():
    action = RecoveryAction.RETRY_ONCE

    recommendation = make_recommendation(action=action)
    recommendation.predicted_category = "synchronization"
    recommendation.retry_eligibility = RecoveryEligibility.ELIGIBLE
    recommendation.max_retries = 1

    context = SafetyContext(
        environment_healthy=True,
        safe_to_repeat=True,
        current_retry_count=0,
    )

    result = validate_execution_request(
        recommendation=recommendation,
        approval_record=make_approval(
            action=action,
            safety_status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
        ),
        safety_evaluation=make_safety_evaluation(
            action=action,
            status=SafetyStatus.SAFE_TO_REQUEST_APPROVAL,
            allowed=True,
        ),
        safety_context=context,
    )

    assert result.allowed is True
    assert result.blocking_reasons == []