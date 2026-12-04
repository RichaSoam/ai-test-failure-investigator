
import pytest

from src.recovery.approval_manager import (
    get_human_decision,
    record_human_decision,
)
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


def make_safe_evaluation(recommendation):
    context = SafetyContext(
        environment_healthy=True,
        safe_to_repeat=True,
        current_retry_count=0,
    )
    return evaluate_retry_safety(recommendation, context)


def make_blocked_evaluation(recommendation):
    context = SafetyContext(
        environment_healthy=False,
        safe_to_repeat=False,
        current_retry_count=0,
    )
    return evaluate_retry_safety(recommendation, context)


def test_human_can_approve_safety_cleared_recommendation(tmp_path):
    recommendation = make_recommendation()
    safety = make_safe_evaluation(recommendation)
    db_path = tmp_path / "approvals.db"

    record = record_human_decision(
        recommendation=recommendation,
        safety_evaluation=safety,
        decision=ApprovalStatus.APPROVED,
        reviewer="QA Reviewer",
        reason="Reviewed the evidence and safety checks.",
        db_path=db_path,
    )

    assert record.decision == ApprovalStatus.APPROVED
    assert record.reviewer == "QA Reviewer"
    assert recommendation.approval_status == ApprovalStatus.APPROVED
    assert recommendation.approved_by == "QA Reviewer"


def test_approval_is_blocked_when_safety_policy_blocks_retry(tmp_path):
    recommendation = make_recommendation()
    safety = make_blocked_evaluation(recommendation)

    with pytest.raises(ValueError, match="safety policy"):
        record_human_decision(
            recommendation,
            safety,
            ApprovalStatus.APPROVED,
            "QA Reviewer",
            "Attempted approval.",
            tmp_path / "approvals.db",
        )


def test_human_can_reject_even_when_safety_is_blocked(tmp_path):
    recommendation = make_recommendation()
    safety = make_blocked_evaluation(recommendation)

    record = record_human_decision(
        recommendation,
        safety,
        ApprovalStatus.REJECTED,
        "QA Reviewer",
        "Environment is unhealthy.",
        tmp_path / "approvals.db",
    )

    assert record.decision == ApprovalStatus.REJECTED
    assert recommendation.approval_status == ApprovalStatus.REJECTED


def test_decision_is_persisted_and_can_be_retrieved(tmp_path):
    recommendation = make_recommendation()
    safety = make_safe_evaluation(recommendation)
    db_path = tmp_path / "approvals.db"

    saved = record_human_decision(
        recommendation,
        safety,
        ApprovalStatus.APPROVED,
        "QA Reviewer",
        "Approved after review.",
        db_path,
    )

    retrieved = get_human_decision(recommendation.scenario_id, db_path)

    assert retrieved is not None
    assert retrieved.approval_id == saved.approval_id
    assert retrieved.decision == ApprovalStatus.APPROVED
    assert retrieved.reason == "Approved after review."


def test_duplicate_decision_is_rejected(tmp_path):
    recommendation = make_recommendation()
    safety = make_safe_evaluation(recommendation)
    db_path = tmp_path / "approvals.db"

    record_human_decision(
        recommendation,
        safety,
        ApprovalStatus.APPROVED,
        "QA Reviewer",
        "First decision.",
        db_path,
    )

    # Use a fresh pending recommendation to simulate a duplicate submission.
    duplicate = make_recommendation()

    with pytest.raises(ValueError, match="already been recorded"):
        record_human_decision(
            duplicate,
            safety,
            ApprovalStatus.APPROVED,
            "Another Reviewer",
            "Duplicate decision.",
            db_path,
        )


def test_pending_is_not_a_valid_human_decision(tmp_path):
    recommendation = make_recommendation()
    safety = make_safe_evaluation(recommendation)

    with pytest.raises(ValueError, match="must be approved or rejected"):
        record_human_decision(
            recommendation,
            safety,
            ApprovalStatus.PENDING,
            "QA Reviewer",
            "Still pending.",
            tmp_path / "approvals.db",
        )


def test_reviewer_and_reason_are_required(tmp_path):
    recommendation = make_recommendation()
    safety = make_safe_evaluation(recommendation)

    with pytest.raises(ValueError, match="Reviewer name is required"):
        record_human_decision(
            recommendation,
            safety,
            ApprovalStatus.APPROVED,
            " ",
            "Reviewed.",
            tmp_path / "approvals.db",
        )


def test_missing_decision_returns_none(tmp_path):
    result = get_human_decision(
        "unknown;scenario",
        tmp_path / "approvals.db",
    )

    assert result is None
