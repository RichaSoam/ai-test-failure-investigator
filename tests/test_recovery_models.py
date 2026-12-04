
import pytest
from pydantic import ValidationError

from src.recovery.recovery_models import (
    RecoveryRecommendation,
    RecoveryAction,
    RecoveryEligibility,
    ApprovalStatus,
)


def test_valid_recovery_recommendation():
    recommendation = RecoveryRecommendation(
        scenario_id="login;scn-003",
        scenario_name="Login with blank username",
        predicted_category="locator",
        recovery_action=RecoveryAction.INVESTIGATE_LOCATOR,
        reason="The locator and button availability need verification.",
        preconditions=["Inspect the locator", "Check button visibility"],
        retry_eligibility=RecoveryEligibility.NOT_ELIGIBLE,
        investigation_status="insufficient_evidence",
        root_cause_confirmed=False,
    )

    assert recommendation.approval_status == ApprovalStatus.PENDING
    assert recommendation.max_retries == 1


def test_invalid_max_retries():
    with pytest.raises(ValidationError):
        RecoveryRecommendation(
            scenario_id="test;scn-001",
            scenario_name="Test scenario",
            predicted_category="synchronization",
            recovery_action=RecoveryAction.RETRY_ONCE,
            reason="Retry after checking the UI.",
            retry_eligibility=RecoveryEligibility.ELIGIBLE,
            max_retries=3,
            investigation_status="likely_cause_identified",
        )


def test_extra_fields_are_rejected():
    with pytest.raises(ValidationError):
        RecoveryRecommendation(
            scenario_id="test;scn-001",
            scenario_name="Test scenario",
            predicted_category="synchronization",
            recovery_action=RecoveryAction.RETRY_ONCE,
            reason="Test reason",
            retry_eligibility=RecoveryEligibility.ELIGIBLE,
            investigation_status="likely_cause_identified",
            unexpected_field="not allowed",
        )
