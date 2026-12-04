
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from src.recovery.recovery_models import ApprovalStatus, RecoveryAction
from src.recovery.safety_policy import SafetyStatus


class HumanApprovalRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_id: str
    scenario_id: str
    recovery_action: RecoveryAction
    decision: ApprovalStatus
    reviewer: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    safety_status: SafetyStatus
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
