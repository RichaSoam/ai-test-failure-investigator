import json

from src.recovery.approval_manager import record_human_decision
from src.recovery.batch_recovery_workflow import (
    build_batch_recovery_review,
)
from src.recovery.recovery_models import (
    ApprovalStatus,
    RecoveryRecommendation,
)
from src.recovery.safety_policy import (
    SafetyContext,
    evaluate_retry_safety,
)


def make_recommendation(
    scenario_id,
    category="synchronization",
    action="retry_once",
    eligibility="conditional",
    investigation_status="likely_cause_identified",
):
    return {
        "scenario_id": scenario_id,
        "scenario_name": f"Scenario {scenario_id}",
        "predicted_category": category,
        "recovery_action": action,
        "reason": "Synthetic test recommendation.",
        "preconditions": [],
        "retry_eligibility": eligibility,
        "max_retries": 1,
        "approval_status": "pending",
        "investigation_status": investigation_status,
        "root_cause_confirmed": False,
    }


def test_batch_workflow_creates_review_report(tmp_path):
    recommendations_path = tmp_path / "recommendations.json"
    contexts_path = tmp_path / "safety_contexts.json"
    output_path = tmp_path / "review.json"
    approval_db_path = tmp_path / "approvals.db"

    recommendations = [
        make_recommendation("scenario-001"),
        make_recommendation(
            "scenario-002",
            category="environment",
            action="check_environment",
            eligibility="conditional",
        ),
    ]

    recommendations_path.write_text(
        json.dumps(recommendations),
        encoding="utf-8",
    )

    report = build_batch_recovery_review(
        recommendations_path,
        contexts_path,
        output_path,
        approval_db_path=approval_db_path,
    )

    assert report["summary"]["total_recommendations"] == 2
    assert report["summary"]["blocked"] == 1
    assert report["summary"]["not_applicable"] == 1
    assert report["summary"]["executed_retries"] == 0
    assert report["summary"]["approved"] == 0
    assert report["summary"]["rejected"] == 0
    assert report["summary"]["pending_human_decisions"] == 2
    assert output_path.exists()


def test_missing_safety_context_blocks_retry(tmp_path):
    recommendations_path = tmp_path / "recommendations.json"
    output_path = tmp_path / "review.json"
    approval_db_path = tmp_path / "approvals.db"

    recommendations_path.write_text(
        json.dumps([make_recommendation("scenario-001")]),
        encoding="utf-8",
    )

    report = build_batch_recovery_review(
        recommendations_path,
        tmp_path / "missing_contexts.json",
        output_path,
        approval_db_path=approval_db_path,
    )

    item = report["review_items"][0]

    assert item["safety"]["allowed_for_approval"] is False
    assert item["safety"]["safety_status"] == "blocked"


def test_verified_safety_context_allows_approval_request(tmp_path):
    recommendations_path = tmp_path / "recommendations.json"
    contexts_path = tmp_path / "safety_contexts.json"
    output_path = tmp_path / "review.json"
    approval_db_path = tmp_path / "approvals.db"

    recommendations_path.write_text(
        json.dumps([make_recommendation("scenario-001")]),
        encoding="utf-8",
    )

    contexts_path.write_text(
        json.dumps(
            {
                "scenario-001": {
                    "environment_healthy": True,
                    "service_healthy": None,
                    "safe_to_repeat": True,
                    "current_retry_count": 0,
                }
            }
        ),
        encoding="utf-8",
    )

    report = build_batch_recovery_review(
        recommendations_path,
        contexts_path,
        output_path,
        approval_db_path=approval_db_path,
    )

    item = report["review_items"][0]

    assert item["safety"]["allowed_for_approval"] is True
    assert (
        item["safety"]["safety_status"]
        == "safe_to_request_approval"
    )


def test_batch_report_keeps_human_decision_pending(tmp_path):
    recommendations_path = tmp_path / "recommendations.json"
    output_path = tmp_path / "review.json"
    approval_db_path = tmp_path / "approvals.db"

    recommendations_path.write_text(
        json.dumps([make_recommendation("scenario-001")]),
        encoding="utf-8",
    )

    report = build_batch_recovery_review(
        recommendations_path,
        tmp_path / "missing_contexts.json",
        output_path,
        approval_db_path=approval_db_path,
    )

    item = report["review_items"][0]

    assert item["human_approval"]["status"] == "pending"
    assert item["execution"]["executed"] is False
    assert item["execution"]["retry_count"] == 0


def test_batch_report_includes_persisted_human_decisions(tmp_path):
    recommendations_path = tmp_path / "recommendations.json"
    contexts_path = tmp_path / "safety_contexts.json"
    output_path = tmp_path / "review.json"
    approval_db_path = tmp_path / "approvals.db"

    recommendations = [
        make_recommendation(
            "scenario-approved",
            action="check_environment",
        ),
        make_recommendation(
            "scenario-rejected",
            action="check_environment",
        ),
        make_recommendation(
            "scenario-pending",
            action="check_environment",
        ),
    ]

    recommendations_path.write_text(
        json.dumps(recommendations),
        encoding="utf-8",
    )

    # Record an approval and rejection in SQLite.
    for scenario_id, decision, reason in [
        (
            "scenario-approved",
            ApprovalStatus.APPROVED,
            "Human reviewer accepted the recommendation.",
        ),
        (
            "scenario-rejected",
            ApprovalStatus.REJECTED,
            "Human reviewer disagreed with the recommendation.",
        ),
    ]:
        recommendation = RecoveryRecommendation.model_validate(
            next(
                item for item in recommendations
                if item["scenario_id"] == scenario_id
            )
        )

        safety = evaluate_retry_safety(
            recommendation,
            SafetyContext(),
        )

        record_human_decision(
            recommendation=recommendation,
            safety_evaluation=safety,
            decision=decision,
            reviewer="QA Reviewer",
            reason=reason,
            db_path=approval_db_path,
        )

    # Generate the batch report using the same database.
    report = build_batch_recovery_review(
        recommendations_path,
        contexts_path,
        output_path,
        approval_db_path=approval_db_path,
    )

    summary = report["summary"]

    assert summary["approved"] == 1
    assert summary["rejected"] == 1
    assert summary["pending_human_decisions"] == 1

    items = {
        item["scenario_id"]: item
        for item in report["review_items"]
    }

    assert (
        items["scenario-approved"]["human_approval"]["status"]
        == "approved"
    )
    assert (
        items["scenario-approved"]["human_approval"]["reviewer"]
        == "QA Reviewer"
    )

    assert (
        items["scenario-rejected"]["human_approval"]["status"]
        == "rejected"
    )
    assert (
        items["scenario-rejected"]["human_approval"]["reason"]
        == "Human reviewer disagreed with the recommendation."
    )

    assert (
        items["scenario-pending"]["human_approval"]["status"]
        == "pending"
    )

    # Human approval does not mean execution happened.
    assert all(
        item["execution"]["executed"] is False
        for item in report["review_items"]
    )
