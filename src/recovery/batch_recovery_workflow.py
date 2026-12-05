
import json

from pathlib import Path
from typing import Any

from src.recovery.recovery_models import RecoveryRecommendation
from src.recovery.safety_policy import (
    SafetyContext,
    SafetyStatus,
    evaluate_retry_safety,
)
from src.recovery.approval_manager import get_human_decision


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_RECOMMENDATIONS_PATH = (
    PROJECT_ROOT / "test_data" / "recovery_recommendations.json"
)
DEFAULT_SAFETY_CONTEXTS_PATH = (
    PROJECT_ROOT / "test_data" / "safety_contexts.json"
)
DEFAULT_OUTPUT_PATH = (
    PROJECT_ROOT / "test_data" / "batch_recovery_review.json"
)
DEFAULT_APPROVAL_DB_PATH = (
    PROJECT_ROOT / "data" / "recovery_approvals.db"
)

def load_recommendations(path: str | Path) -> list[RecoveryRecommendation]:
    """Load recovery recommendations from the planner output."""

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        items = data.get("recommendations")

        if items is None:
            items = data.get("recovery_recommendations")

        if items is None and isinstance(data.get("report"), dict):
            items = data["report"].get("recommendations")

        if items is None:
            raise ValueError(
                "Could not find recommendations in the input JSON. "
                "Expected a list or a 'recommendations' field."
            )
    else:
        raise ValueError("Recovery recommendations must be a JSON list or object.")

    if not isinstance(items, list):
        raise ValueError("The recommendations field must contain a list.")

    return [
        RecoveryRecommendation.model_validate(item)
        for item in items
    ]


def load_safety_contexts(
    path: str | Path,
) -> dict[str, SafetyContext]:
    """
    Load explicitly verified safety facts.

    If the file does not exist, no safety facts are assumed.
    """

    path = Path(path)

    if not path.exists():
        return {}

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(
            "Safety contexts must be a JSON object keyed by scenario ID."
        )

    return {
        scenario_id: SafetyContext.model_validate(context)
        for scenario_id, context in data.items()
    }


def build_batch_recovery_review(
    recommendations_path: str | Path = DEFAULT_RECOMMENDATIONS_PATH,
    safety_contexts_path: str | Path = DEFAULT_SAFETY_CONTEXTS_PATH,
    output_path: str | Path = DEFAULT_OUTPUT_PATH,
    approval_db_path: str | Path = DEFAULT_APPROVAL_DB_PATH,
) -> dict[str, Any]:
    """Evaluate recovery recommendations and prepare a human review report."""

    recommendations = load_recommendations(recommendations_path)
    safety_contexts = load_safety_contexts(safety_contexts_path)

    review_items = []

    for recommendation in recommendations:
        context = safety_contexts.get(
            recommendation.scenario_id,
            SafetyContext(),
        )

        safety = evaluate_retry_safety(recommendation, context)

        saved_decision = get_human_decision(
            recommendation.scenario_id,
            approval_db_path,
        )

        if saved_decision:
            human_status = saved_decision.decision.value
            reviewer = saved_decision.reviewer
            review_reason = saved_decision.reason
            approval_id = saved_decision.approval_id
        else:
            human_status = recommendation.approval_status.value
            reviewer = recommendation.approved_by
            review_reason = recommendation.approval_reason
            approval_id = None

        review_items.append(
            {
                "scenario_id": recommendation.scenario_id,
                "scenario_name": recommendation.scenario_name,
                "predicted_category": recommendation.predicted_category,
                "recovery_action": recommendation.recovery_action.value,
                "reason": recommendation.reason,
                "retry_eligibility": recommendation.retry_eligibility.value,
                "safety": safety.model_dump(mode="json"),
                "human_approval": {
                    "status": human_status,
                    "reviewer": reviewer,
                    "reason": review_reason,
                    "approval_id": approval_id,
                },
                "execution": {
                    "executed": False,
                    "retry_count": 0,
                },
            }
        )

    total = len(review_items)

    safe_to_review = sum(
        item["safety"]["safety_status"]
        == SafetyStatus.SAFE_TO_REQUEST_APPROVAL.value
        for item in review_items
    )

    blocked = sum(
        item["safety"]["safety_status"] == SafetyStatus.BLOCKED.value
        for item in review_items
    )

    not_applicable = sum(
        item["safety"]["safety_status"] == SafetyStatus.NOT_APPLICABLE.value
        for item in review_items
    )

    approved = sum(
        item["human_approval"]["status"] == "approved"
        for item in review_items
    )

    rejected = sum(
        item["human_approval"]["status"] == "rejected"
        for item in review_items
    )

    pending = sum(
        item["human_approval"]["status"] == "pending"
        for item in review_items
    )

    report = {
     "summary": {
        "total_recommendations": total,
        "safe_to_request_approval": safe_to_review,
        "blocked": blocked,
        "not_applicable": not_applicable,
        "approved": approved,
        "rejected": rejected,
        "pending_human_decisions": pending,
        "executed_retries": 0,
        },
    "review_items": review_items,
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print(f"Total recommendations: {total}")
    print(f"Safe to request approval: {safe_to_review}")
    print(f"Blocked: {blocked}")
    print(f"Not applicable: {not_applicable}")
    print("Executed retries: 0")
    print(f"Review report saved to: {output_path}")

    return report


if __name__ == "__main__":
    build_batch_recovery_review()
