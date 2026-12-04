
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from src.recovery.recovery_models import (
    ApprovalStatus,
    RecoveryAction,
    RecoveryEligibility,
    RecoveryRecommendation,
)


class SafetyStatus(str, Enum):
    SAFE_TO_REQUEST_APPROVAL = "safe_to_request_approval"
    BLOCKED = "blocked"
    NOT_APPLICABLE = "not_applicable"


class SafetyContext(BaseModel):
    """Facts that must be explicitly checked before a retry can be approved."""

    model_config = ConfigDict(extra="forbid")

    environment_healthy: Optional[bool] = None
    service_healthy: Optional[bool] = None
    safe_to_repeat: Optional[bool] = None
    current_retry_count: int = Field(default=0, ge=0)


class SafetyEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str
    recovery_action: RecoveryAction
    safety_status: SafetyStatus
    allowed_for_approval: bool
    checks_passed: List[str] = Field(default_factory=list)
    blocking_reasons: List[str] = Field(default_factory=list)


def evaluate_retry_safety(
    recommendation: RecoveryRecommendation,
    context: SafetyContext,
) -> SafetyEvaluation:
    """
    Evaluate whether a retry recommendation may proceed to human approval.

    This function does not approve or execute retries.
    Missing safety information is treated as a failure.
    """

    if recommendation.recovery_action != RecoveryAction.RETRY_ONCE:
        return SafetyEvaluation(
            scenario_id=recommendation.scenario_id,
            recovery_action=recommendation.recovery_action,
            safety_status=SafetyStatus.NOT_APPLICABLE,
            allowed_for_approval=False,
            blocking_reasons=[
                "This recommendation is not a retry action."
            ],
        )

    checks_passed = []
    blocking_reasons = []

    if recommendation.investigation_status != "likely_cause_identified":
        blocking_reasons.append(
            "A likely cause has not been identified."
        )
    else:
        checks_passed.append("Likely cause identified.")

    if recommendation.retry_eligibility not in (
        RecoveryEligibility.ELIGIBLE,
        RecoveryEligibility.CONDITIONAL,
    ):
        blocking_reasons.append(
            "The recovery recommendation is not eligible for retry."
        )
    else:
        checks_passed.append("Recovery recommendation permits retry consideration.")

    if recommendation.approval_status != ApprovalStatus.PENDING:
        blocking_reasons.append(
            "Recommendation is not pending human approval."
        )
    else:
        checks_passed.append("Human approval is still pending.")

    if context.current_retry_count >= recommendation.max_retries:
        blocking_reasons.append(
            "The maximum permitted retry count has already been reached."
        )
    else:
        checks_passed.append("Retry limit has not been reached.")

    if context.safe_to_repeat is not True:
        blocking_reasons.append(
            "Scenario safety has not been explicitly confirmed. "
            "Check idempotency, test-data uniqueness, cleanup, and side effects."
        )
    else:
        checks_passed.append("Scenario is confirmed safe to repeat.")

    if recommendation.predicted_category == "synchronization":
        if context.environment_healthy is not True:
            blocking_reasons.append(
                "Environment health has not been confirmed."
            )
        else:
            checks_passed.append("Environment health is confirmed.")

    if recommendation.predicted_category == "api_backend":
        if context.service_healthy is not True:
            blocking_reasons.append(
                "Backend service health has not been confirmed."
            )
        else:
            checks_passed.append("Backend service health is confirmed.")

    allowed = len(blocking_reasons) == 0

    return SafetyEvaluation(
        scenario_id=recommendation.scenario_id,
        recovery_action=recommendation.recovery_action,
        safety_status=(
            SafetyStatus.SAFE_TO_REQUEST_APPROVAL
            if allowed
            else SafetyStatus.BLOCKED
        ),
        allowed_for_approval=allowed,
        checks_passed=checks_passed,
        blocking_reasons=blocking_reasons,
    )
