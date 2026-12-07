
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


FailureCategory = Literal[
    "synchronization",
    "api_backend",
    "locator",
    "environment",
    "test_data",
    "application_defect",
    "unknown",
]


class FailureClassification(BaseModel):
    """Structured classification of a test failure.

    needs_more_evidence indicates whether additional evidence is required
    to assign a reliable failure category. It does not indicate whether
    the underlying root cause has been confirmed.
    """

    model_config = ConfigDict(extra="forbid")

    category: FailureCategory

    confidence: float = Field(ge=0.0, le=1.0)

    likely_cause: str

    reasoning: str

    evidence: list[str] = Field(min_length=1)

    recommended_investigation: str

    needs_more_evidence: bool

    @field_validator("recommended_investigation", mode="before")
    @classmethod
    def normalise_investigation(cls, value):
        if isinstance(value, list):
            return " ".join(str(item) for item in value)

        return value

    @field_validator("evidence", mode="before")
    @classmethod
    def normalise_evidence(cls, value):
        if isinstance(value, str):
            return [value]

        return value
