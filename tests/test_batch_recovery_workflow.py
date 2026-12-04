
import json

from src.recovery.batch_recovery_workflow import (
    build_batch_recovery_review,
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
    )

    assert report["summary"]["total_recommendations"] == 2
    assert report["summary"]["blocked"] == 1
    assert report["summary"]["not_applicable"] == 1
    assert report["summary"]["executed_retries"] == 0
    assert output_path.exists()


def test_missing_safety_context_blocks_retry(tmp_path):
    recommendations_path = tmp_path / "recommendations.json"
    output_path = tmp_path / "review.json"

    recommendations_path.write_text(
        json.dumps([make_recommendation("scenario-001")]),
        encoding="utf-8",
    )

    report = build_batch_recovery_review(
        recommendations_path,
        tmp_path / "missing_contexts.json",
        output_path,
    )

    item = report["review_items"][0]

    assert item["safety"]["allowed_for_approval"] is False
    assert item["safety"]["safety_status"] == "blocked"


def test_verified_safety_context_allows_approval_request(tmp_path):
    recommendations_path = tmp_path / "recommendations.json"
    contexts_path = tmp_path / "safety_contexts.json"
    output_path = tmp_path / "review.json"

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

    recommendations_path.write_text(
        json.dumps([make_recommendation("scenario-001")]),
        encoding="utf-8",
    )

    report = build_batch_recovery_review(
        recommendations_path,
        tmp_path / "missing_contexts.json",
        output_path,
    )

    item = report["review_items"][0]

    assert item["human_approval"]["status"] == "pending"
    assert item["execution"]["executed"] is False
    assert item["execution"]["retry_count"] == 0
