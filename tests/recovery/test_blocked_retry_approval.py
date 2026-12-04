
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


def test_blocked_retry_cannot_be_approved():

    recommendation = RecoveryRecommendation(
        scenario_id="TEST-RETRY-001",
        scenario_name="Blocked retry safety test",
        predicted_category="synchronization",
        recovery_action=RecoveryAction.RETRY_ONCE,
        reason="Testing blocked retry approval",
        preconditions=["Environment health must be verified"],
        retry_eligibility=RecoveryEligibility.ELIGIBLE,
        max_retries=1,
        approval_status=ApprovalStatus.PENDING,
        investigation_status="likely_cause_identified",
    )

    # Deliberately leave safety information unconfirmed.
    context = SafetyContext(
        environment_healthy=None,
        safe_to_repeat=None,
        current_retry_count=0,
    )

    safety = evaluate_retry_safety(recommendation, context)

    assert safety.safety_status == SafetyStatus.BLOCKED
    assert safety.allowed_for_approval is False
    assert safety.blocking_reasons

    print("Safety status:", safety.safety_status.value)
    print("Approval allowed:", safety.allowed_for_approval)
    print("Blocking reasons:", safety.blocking_reasons)
