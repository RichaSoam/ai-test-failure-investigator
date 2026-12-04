
import pytest

from src.recovery.recovery_models import (
    ApprovalStatus,
    RecoveryAction,
    RecoveryEligibility,
    RecoveryRecommendation,
)
from src.recovery.safety_policy import (
    SafetyContext,
    evaluate_retry_safety,
)
from src.recovery.approval_manager import record_human_decision


def test_blocked_retry_cannot_be_approved(tmp_path):

    recommendation = RecoveryRecommendation(
        scenario_id="TEST-RETRY-002",
        scenario_name="Blocked retry approval manager test",
        predicted_category="synchronization",
        recovery_action=RecoveryAction.RETRY_ONCE,
        reason="Testing backend approval protection",
        retry_eligibility=RecoveryEligibility.ELIGIBLE,
        max_retries=1,
        approval_status=ApprovalStatus.PENDING,
        investigation_status="likely_cause_identified",
    )

    context = SafetyContext(
        environment_healthy=None,
        safe_to_repeat=None,
        current_retry_count=0,
    )

    safety = evaluate_retry_safety(recommendation, context)

    with pytest.raises(ValueError, match="Cannot approve"):
        record_human_decision(
            recommendation=recommendation,
            safety_evaluation=safety,
            decision=ApprovalStatus.APPROVED,
            reviewer="QA_Test_Reviewer",
            reason="Attempting to approve blocked retry",
            db_path=tmp_path / "test_approvals.db",
        )

    print("Blocked retry approval correctly rejected.")
