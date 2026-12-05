from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class QAOutcome(str, Enum):
    RESOLVED = "resolved"
    NOT_RESOLVED = "not_resolved"
    INCONCLUSIVE = "inconclusive"


class QAFeedback(BaseModel):
    model_config = ConfigDict(extra="forbid")

    feedback_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    scenario_id: str

    actual_failure_category: str
    actual_finding: str
    action_taken: str

    qa_outcome: QAOutcome

    corrected_ai_category: Optional[str] = None

    reviewer: str
    feedback_notes: Optional[str] = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )