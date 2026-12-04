
from src.recovery.recovery_planner import plan_recovery
from src.recovery.recovery_models import (
    RecoveryAction,
    RecoveryEligibility,
)


def make_investigation(category, status="likely_cause_identified"):
    return {
        "scenario_id": "test;scn-001",
        "scenario_name": "Sample scenario",
        "predicted_category": category,
        "likely_cause": "Sample likely cause",
        "confidence": 0.8,
        "missing_evidence": [],
        "investigation_status": status,
        "root_cause_confirmed": False,
    }


def test_insufficient_evidence_overrides_synchronization():
    result = plan_recovery(
        make_investigation("synchronization", "insufficient_evidence")
    )

    assert result.recovery_action == RecoveryAction.MANUAL_INVESTIGATION
    assert result.retry_eligibility == RecoveryEligibility.NOT_ELIGIBLE


def test_synchronization_is_conditional():
    result = plan_recovery(make_investigation("synchronization"))

    assert result.recovery_action == RecoveryAction.RETRY_ONCE
    assert result.retry_eligibility == RecoveryEligibility.CONDITIONAL


def test_environment_requires_health_check():
    result = plan_recovery(make_investigation("environment"))

    assert result.recovery_action == RecoveryAction.CHECK_ENVIRONMENT
    assert result.retry_eligibility == RecoveryEligibility.CONDITIONAL


def test_locator_is_not_eligible_for_retry():
    result = plan_recovery(make_investigation("locator"))

    assert result.recovery_action == RecoveryAction.INVESTIGATE_LOCATOR
    assert result.retry_eligibility == RecoveryEligibility.NOT_ELIGIBLE


def test_test_data_requires_investigation():
    result = plan_recovery(make_investigation("test_data"))

    assert result.recovery_action == RecoveryAction.INVESTIGATE_TEST_DATA
    assert result.retry_eligibility == RecoveryEligibility.NOT_ELIGIBLE


def test_application_defect_is_not_retried():
    result = plan_recovery(make_investigation("application_defect"))

    assert (
        result.recovery_action
        == RecoveryAction.INVESTIGATE_APPLICATION_DEFECT
    )
    assert result.retry_eligibility == RecoveryEligibility.NOT_ELIGIBLE


def test_unknown_category_requires_human_review():
    result = plan_recovery(make_investigation("unknown"))

    assert result.recovery_action == RecoveryAction.MANUAL_INVESTIGATION
    assert (
        result.retry_eligibility
        == RecoveryEligibility.REQUIRES_HUMAN_REVIEW
    )
