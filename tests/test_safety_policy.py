
import pytest

from src.recovery.recovery_models import (
    ApprovalStatus,
    RecoveryAction,
    RecoveryEligibility,
    RecoveryRecommendation,
)
from src.recovery.safety_policy import (
    SafetyContext,
    SafetyStatus,
    evaluate_retry_safety,
)


def make_recommendation(**overrides):
    values = {
        "scenario_id": "login;scn-003",
        "scenario_name": "User can log in",
        "predicted_category": "synchronization",
        "recovery_action": RecoveryAction.RETRY_ONCE,
        "reason": "Possible timing issue.",
        "preconditions": ["Application is ready."],
        "retry_eligibility": RecoveryEligibility.CONDITIONAL,
        "max_retries": 1,
        "approval_status": ApprovalStatus.PENDING,
        "investigation_status": "likely_cause_identified",
        "root_cause_confirmed": False,
    }
    values.update(overrides)
    return RecoveryRecommendation(**values)


def make_safe_context(**overrides):
    values = {
        "environment_healthy": True,
        "service_healthy": None,
        "safe_to_repeat": True,
        "current_retry_count": 0,
    }
    values.update(overrides)
    return SafetyContext(**values)


def test_retry_is_safe_to_request_approval_when_all_checks_pass():
    result = evaluate_retry_safety(
        make_recommendation(),
        make_safe_context(),
    )

    assert result.safety_status == SafetyStatus.SAFE_TO_REQUEST_APPROVAL
    assert result.allowed_for_approval is True
    assert result.blocking_reasons == []


@pytest.mark.parametrize(
    "context_override",
    [
        {"environment_healthy": False},
        {"environment_healthy": None},
        {"safe_to_repeat": False},
        {"safe_to_repeat": None},
        {"current_retry_count": 1},
    ],
)
def test_retry_is_blocked_when_a_required_check_fails_or_is_missing(
    context_override,
):
    result = evaluate_retry_safety(
        make_recommendation(),
        make_safe_context(**context_override),
    )

    assert result.safety_status == SafetyStatus.BLOCKED
    assert result.allowed_for_approval is False
    assert result.blocking_reasons


def test_retry_is_blocked_when_likely_cause_is_not_identified():
    result = evaluate_retry_safety(
        make_recommendation(investigation_status="insufficient_evidence"),
        make_safe_context(),
    )

    assert result.allowed_for_approval is False
    assert any(
        "likely cause" in reason.lower()
        for reason in result.blocking_reasons
    )


def test_retry_is_blocked_when_recommendation_is_not_pending():
    result = evaluate_retry_safety(
        make_recommendation(approval_status=ApprovalStatus.APPROVED),
        make_safe_context(),
    )

    assert result.allowed_for_approval is False
    assert any(
        "pending human approval" in reason.lower()
        for reason in result.blocking_reasons
    )


def test_api_retry_requires_backend_health_confirmation():
    recommendation = make_recommendation(predicted_category="api_backend")

    result = evaluate_retry_safety(
        recommendation,
        make_safe_context(service_healthy=None),
    )

    assert result.allowed_for_approval is False
    assert any(
        "backend service health" in reason.lower()
        for reason in result.blocking_reasons
    )


def test_non_retry_recommendation_is_not_applicable():
    recommendation = make_recommendation(
        recovery_action=RecoveryAction.CHECK_ENVIRONMENT
    )

    result = evaluate_retry_safety(
        recommendation,
        make_safe_context(),
    )

    assert result.safety_status == SafetyStatus.NOT_APPLICABLE
    assert result.allowed_for_approval is False


def test_root_cause_confirmation_does_not_override_failed_safety_check():
    result = evaluate_retry_safety(
        make_recommendation(root_cause_confirmed=True),
        make_safe_context(safe_to_repeat=False),
    )

    assert result.allowed_for_approval is False
    assert result.blocking_reasons
