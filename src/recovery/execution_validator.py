from pydantic import BaseModel, ConfigDict, Field

from src.recovery.approval_models import HumanApprovalRecord
from src.recovery.execution_models import ExecutionMode
from src.recovery.recovery_models import (
    ApprovalStatus,
    RecoveryAction,
    RecoveryEligibility,
    RecoveryRecommendation,
)
from src.recovery.safety_policy import (
    SafetyContext,
    SafetyEvaluation,
    SafetyStatus,
)


class ExecutionValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str
    recovery_action: RecoveryAction
    execution_mode: ExecutionMode
    allowed: bool
    blocking_reasons: list[str] = Field(default_factory=list)


def validate_execution_request(
    recommendation: RecoveryRecommendation,
    approval_record: HumanApprovalRecord,
    safety_evaluation: SafetyEvaluation,
    execution_mode: ExecutionMode = ExecutionMode.DRY_RUN,
    safety_context: SafetyContext | None = None,
) -> ExecutionValidationResult:
    """
    Validate whether an approved recovery recommendation can proceed
    to the dry-run execution stage.

    This function never executes a recovery action.
    Live execution is blocked in this implementation.
    """

    blocking_reasons = []

    # 1. Live execution is not supported yet.
    if execution_mode != ExecutionMode.DRY_RUN:
        blocking_reasons.append(
            "Live execution is disabled. Only dry-run is permitted."
        )

    # 2. Recommendation must have an approved status.
    if recommendation.approval_status != ApprovalStatus.APPROVED:
        blocking_reasons.append(
            "Recommendation does not have approved status."
        )

    # 3. Persisted human decision must be approved.
    if approval_record.decision != ApprovalStatus.APPROVED:
        blocking_reasons.append(
            "No approved human decision was found."
        )

    # 4. Approval must belong to this recommendation.
    if approval_record.scenario_id != recommendation.scenario_id:
        blocking_reasons.append(
            "Approval and recommendation scenario IDs do not match."
        )

    if approval_record.recovery_action != recommendation.recovery_action:
        blocking_reasons.append(
            "Approval and recommendation actions do not match."
        )

    # 5. Safety evaluation must belong to this recommendation.
    if safety_evaluation.scenario_id != recommendation.scenario_id:
        blocking_reasons.append(
            "Safety evaluation and recommendation scenario IDs do not match."
        )

    if safety_evaluation.recovery_action != recommendation.recovery_action:
        blocking_reasons.append(
            "Safety evaluation and recommendation actions do not match."
        )

    # 6. NO_ACTION must never enter execution.
    if recommendation.recovery_action == RecoveryAction.NO_ACTION:
        blocking_reasons.append(
            "NO_ACTION recommendations cannot be executed."
        )

    # 7. Retry-specific execution checks.
    if recommendation.recovery_action == RecoveryAction.RETRY_ONCE:

        if approval_record.safety_status != SafetyStatus.SAFE_TO_REQUEST_APPROVAL:
            blocking_reasons.append(
                "The saved approval does not contain a safe retry status."
            )

        if (
            safety_evaluation.safety_status
            != SafetyStatus.SAFE_TO_REQUEST_APPROVAL
            or not safety_evaluation.allowed_for_approval
        ):
            blocking_reasons.append(
                "The original retry safety evaluation did not pass."
            )

        if recommendation.investigation_status != "likely_cause_identified":
            blocking_reasons.append(
                "A likely cause has not been identified."
            )

        if recommendation.retry_eligibility not in (
            RecoveryEligibility.ELIGIBLE,
            RecoveryEligibility.CONDITIONAL,
        ):
            blocking_reasons.append(
                "The recommendation is not eligible for retry."
            )

        if safety_context is None:
            blocking_reasons.append(
                "Current safety context is required before retry."
            )
        else:
            if safety_context.current_retry_count >= recommendation.max_retries:
                blocking_reasons.append(
                    "Maximum retry count has been reached."
                )

            if safety_context.safe_to_repeat is not True:
                blocking_reasons.append(
                    "Scenario safety to repeat has not been confirmed."
                )

            if recommendation.predicted_category == "synchronization":
                if safety_context.environment_healthy is not True:
                    blocking_reasons.append(
                        "Environment health is not confirmed."
                    )

            if recommendation.predicted_category == "api_backend":
                if safety_context.service_healthy is not True:
                    blocking_reasons.append(
                        "Backend service health is not confirmed."
                    )

    # 8. Non-retry recommendations must have NOT_APPLICABLE safety.
    elif recommendation.recovery_action != RecoveryAction.NO_ACTION:

        if approval_record.safety_status != SafetyStatus.NOT_APPLICABLE:
            blocking_reasons.append(
                "Unexpected safety status for a non-retry recommendation."
            )

        if safety_evaluation.safety_status != SafetyStatus.NOT_APPLICABLE:
            blocking_reasons.append(
                "Unexpected safety evaluation for a non-retry recommendation."
            )

    return ExecutionValidationResult(
        scenario_id=recommendation.scenario_id,
        recovery_action=recommendation.recovery_action,
        execution_mode=execution_mode,
        allowed=len(blocking_reasons) == 0,
        blocking_reasons=blocking_reasons,
    )
