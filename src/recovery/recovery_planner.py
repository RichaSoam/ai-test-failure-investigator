
import json
from pathlib import Path
from typing import Any

from src.recovery.recovery_models import (
    RecoveryRecommendation,
    RecoveryAction,
    RecoveryEligibility,
)


ROOT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = ROOT_DIR / "test_data" / "investigation_results.json"
OUTPUT_FILE = ROOT_DIR / "test_data" / "recovery_recommendations.json"


def plan_recovery(investigation: dict[str, Any]) -> RecoveryRecommendation:
    scenario_id = investigation["scenario_id"]
    scenario_name = investigation["scenario_name"]
    category = investigation["predicted_category"].lower()
    status = investigation["investigation_status"]
    root_confirmed = investigation["root_cause_confirmed"]

    missing_evidence = investigation.get("missing_evidence", [])

    # Conservative default
    action = RecoveryAction.MANUAL_INVESTIGATION
    eligibility = RecoveryEligibility.REQUIRES_HUMAN_REVIEW
    reason = "The failure requires manual investigation."
    preconditions = list(missing_evidence)

    # Insufficient evidence takes priority over category.
    if status == "insufficient_evidence":
        action = RecoveryAction.MANUAL_INVESTIGATION
        eligibility = RecoveryEligibility.NOT_ELIGIBLE
        reason = (
            "Insufficient evidence is available to justify a safe retry. "
            "Collect the missing evidence before considering recovery."
        )

    elif category == "synchronization":
        action = RecoveryAction.RETRY_ONCE
        eligibility = RecoveryEligibility.CONDITIONAL
        reason = (
            "The failure is classified as synchronization-related. "
            "Check application readiness and confirm retry safety first."
        )
        preconditions.extend([
            "Confirm the application and target element are ready.",
            "Confirm the scenario is safe to execute again.",
        ])

    elif category == "environment":
        action = RecoveryAction.CHECK_ENVIRONMENT
        eligibility = RecoveryEligibility.CONDITIONAL
        reason = (
            "The failure may be caused by an environment or browser-driver "
            "problem. Verify environment health before considering a retry."
        )
        preconditions.extend([
            "Check browser and WebDriver availability.",
            "Check test VM and host resource health.",
        ])

    elif category == "api_backend":
        action = RecoveryAction.CHECK_SERVICE_HEALTH
        eligibility = RecoveryEligibility.CONDITIONAL
        reason = (
            "The failure involves an API or backend operation. "
            "Check service health and response details before retrying."
        )
        preconditions.extend([
            "Check service health and availability.",
            "Inspect response status and error details.",
        ])

    elif category == "locator":
        action = RecoveryAction.INVESTIGATE_LOCATOR
        eligibility = RecoveryEligibility.NOT_ELIGIBLE
        reason = (
            "Verify locator correctness and element state before "
            "considering another test execution."
        )
        preconditions.extend([
            "Inspect the locator and relevant DOM state.",
            "Confirm the expected element is present and interactable.",
        ])

    elif category == "test_data":
        action = RecoveryAction.INVESTIGATE_TEST_DATA
        eligibility = RecoveryEligibility.NOT_ELIGIBLE
        reason = (
            "Investigate test data validity, uniqueness and cleanup "
            "before executing the scenario again."
        )
        preconditions.extend([
            "Check whether test data already exists.",
            "Verify cleanup and test isolation.",
        ])

    elif category == "application_defect":
        action = RecoveryAction.INVESTIGATE_APPLICATION_DEFECT
        eligibility = RecoveryEligibility.NOT_ELIGIBLE
        reason = (
            "The failure may indicate an application defect. "
            "Investigate expected versus actual application behaviour."
        )
        preconditions.extend([
            "Verify the expected business behaviour.",
            "Review application logs and relevant changes.",
        ])

    # A confirmed root cause does not automatically make a retry safe.
    if root_confirmed:
        preconditions.append(
            "Review the confirmed root cause and explicitly validate "
            "whether rerunning is safe."
        )

    return RecoveryRecommendation(
        scenario_id=scenario_id,
        scenario_name=scenario_name,
        predicted_category=category,
        recovery_action=action,
        reason=reason,
        preconditions=preconditions,
        retry_eligibility=eligibility,
        investigation_status=status,
        root_cause_confirmed=root_confirmed,
    )


def generate_recovery_plan() -> dict:
    with INPUT_FILE.open() as file:
        data = json.load(file)

    report = data["report"]
    investigations = report["investigations"]

    recommendations = [
        plan_recovery(item).model_dump(mode="json")
        for item in investigations
    ]

    output = {
        "execution_id": report["execution_id"],
        "application": report["application"],
        "application_version": report["application_version"],
        "total_recommendations": len(recommendations),
        "recommendations": recommendations,
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w") as file:
        json.dump(output, file, indent=2)

    return output


if __name__ == "__main__":
    result = generate_recovery_plan()

    print("Recovery planning completed")
    print("Execution ID:", result["execution_id"])
    print("Total recommendations:", result["total_recommendations"])
    print("Output:", OUTPUT_FILE)

    for recommendation in result["recommendations"]:
        print(
            recommendation["scenario_id"],
            "|",
            recommendation["recovery_action"],
            "|",
            recommendation["retry_eligibility"],
        )
