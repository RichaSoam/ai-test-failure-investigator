import pytest

from src.recovery.safety_policy import (
    SafetyEvaluation,
    SafetyStatus,
)
from src.recovery.approval_manager import record_human_decision
from src.recovery.recovery_models import (
    ApprovalStatus,
    RecoveryAction,
    RecoveryEligibility,
    RecoveryRecommendation,
)


def test_duplicate_decision_is_prevented(tmp_path):

    recommendation = RecoveryRecommendation(
        scenario_id="TEST-DUPLICATE-001",
        scenario_name="Duplicate approval test",
        predicted_category="application_defect",
        recovery_action=RecoveryAction.INVESTIGATE_APPLICATION_DEFECT,
        reason="Testing duplicate decision prevention",
        retry_eligibility=RecoveryEligibility.NOT_ELIGIBLE,
        investigation_status="likely_cause_identified",
    )

    safety = SafetyEvaluation(
        scenario_id="TEST-DUPLICATE-001",
        recovery_action=RecoveryAction.INVESTIGATE_APPLICATION_DEFECT,
        safety_status=SafetyStatus.NOT_APPLICABLE,
        allowed_for_approval=False,
        blocking_reasons=["Not a retry action"],
    )

    db_path = tmp_path / "duplicate_test.db"

    # First decision should succeed.
    record_human_decision(
        recommendation,
        safety,
        ApprovalStatus.APPROVED,
        "QA_Test_Reviewer",
        "First approval",
        db_path,
    )

    # Second decision should fail.
    with pytest.raises(ValueError, match="already has a decision"):
        record_human_decision(
            recommendation,
            safety,
            ApprovalStatus.APPROVED,
            "QA_Test_Reviewer",
            "Duplicate approval attempt",
            db_path,
        )

    print("Duplicate decision correctly prevented.")
