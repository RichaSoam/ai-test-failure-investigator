from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from src.recovery.recovery_models import RecoveryAction


class ExecutionMode(str, Enum):
    DRY_RUN = "dry_run"
    LIVE = "live"


class ExecutionStatus(str, Enum):
    PENDING = "pending"
    BLOCKED = "blocked"
    SIMULATED = "simulated"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class RecoveryExecutionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    execution_id: str
    scenario_id: str
    approval_id: str

    recovery_action: RecoveryAction
    execution_mode: ExecutionMode = ExecutionMode.DRY_RUN
    execution_status: ExecutionStatus = ExecutionStatus.PENDING

    attempt_number: int = Field(default=1, ge=1)
    max_attempts: int = Field(default=1, ge=1, le=1)

    message: str = ""
    blocking_reasons: List[str] = Field(default_factory=list)

    requested_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    completed_at: Optional[datetime] = None
