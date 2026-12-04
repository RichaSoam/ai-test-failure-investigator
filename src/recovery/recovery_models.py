
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, ConfigDict


class RecoveryAction(str, Enum):
    RETRY_ONCE = "retry_once"
    CHECK_ENVIRONMENT = "check_environment"
    CHECK_SERVICE_HEALTH = "check_service_health"
    INVESTIGATE_LOCATOR = "investigate_locator"
    INVESTIGATE_TEST_DATA = "investigate_test_data"
    INVESTIGATE_APPLICATION_DEFECT = "investigate_application_defect"
    MANUAL_INVESTIGATION = "manual_investigation"
    NO_ACTION = "no_action"


class RecoveryEligibility(str, Enum):
    ELIGIBLE = "eligible"
    CONDITIONAL = "conditional"
    NOT_ELIGIBLE = "not_eligible"
    REQUIRES_HUMAN_REVIEW = "requires_human_review"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class RecoveryRecommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str
    scenario_name: str
    predicted_category: str

    recovery_action: RecoveryAction
    reason: str

    preconditions: List[str] = Field(default_factory=list)

    retry_eligibility: RecoveryEligibility

    max_retries: int = Field(default=1, ge=0, le=1)

    approval_status: ApprovalStatus = ApprovalStatus.PENDING

    approval_reason: Optional[str] = None
    approved_by: Optional[str] = None

    investigation_status: str
    root_cause_confirmed: bool = False
