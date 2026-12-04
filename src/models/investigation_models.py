
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict, model_validator


InvestigationStatus = Literal[
    "likely_cause_identified",
    "insufficient_evidence",
    "root_cause_confirmed",
    "investigation_error",
]


class EvidenceItem(BaseModel):
    """One piece of evidence used during an investigation."""

    model_config = ConfigDict(extra="forbid")

    source: str
    description: str
    application: str | None = None
    version: str | None = None
    page_number: int | None = None

    evidence_type: Literal[
        "failure_report",
        "application_knowledge",
        "historical_feedback",
        "classification",
        "passed_scenario",
    ]


class EvidenceAssessment(BaseModel):
    """Assessment of one retrieved application knowledge document."""

    model_config = ConfigDict(extra="forbid")

    source: str
    relevant: bool
    reason: str
    supports_likely_cause: bool
    contradicts_likely_cause: bool = False


class AlternativeExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    explanation: str
    supporting_evidence: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalise_string_input(cls, value):
        if isinstance(value, str):
            return {
                "explanation": value,
                "supporting_evidence": [],
            }

        return value


class ScenarioInvestigation(BaseModel):
    """Validated investigation result for one failed scenario."""

    model_config = ConfigDict(extra="forbid")

    scenario_id: str
    scenario_name: str

    predicted_category: str
    likely_cause: str

    confidence: float = Field(ge=0.0, le=1.0)

    cause_supporting_evidence: list[str] = Field(
        default_factory=list
    )
    cause_contradicting_evidence: list[str] = Field(
        default_factory=list
    )

    evidence: list[EvidenceItem] = Field(default_factory=list)

    knowledge_assessment: list[EvidenceAssessment] = Field(
        default_factory=list
    )

    alternative_explanations: list[AlternativeExplanation] = Field(
        default_factory=list
    )

    missing_evidence: list[str] = Field(default_factory=list)
    recommended_action: list[str] = Field(default_factory=list)

    investigation_status: InvestigationStatus
    root_cause_confirmed: bool = False

    @model_validator(mode="before")
    @classmethod
    def normalise_llm_output(cls, value):
        if not isinstance(value, dict):
            return value

        value = value.copy()

        actions = value.get("recommended_action", [])

        if isinstance(actions, str):
            value["recommended_action"] = [
                item.strip()
                for item in actions.splitlines()
                if item.strip()
            ]
        elif actions is None:
            value["recommended_action"] = []

        alternatives = value.get("alternative_explanations", [])

        value["alternative_explanations"] = [
            {
                "explanation": item,
                "supporting_evidence": [],
            }
            if isinstance(item, str)
            else item
            for item in alternatives
        ]

        if value.get("knowledge_assessment") is None:
            value["knowledge_assessment"] = []

        return value

    @model_validator(mode="after")
    def validate_investigation_status(self):
        if self.investigation_status == "root_cause_confirmed":
            if not self.root_cause_confirmed:
                raise ValueError(
                    "root_cause_confirmed status requires "
                    "root_cause_confirmed=True"
                )

        elif self.root_cause_confirmed:
            raise ValueError(
                "root_cause_confirmed=True requires "
                "root_cause_confirmed status"
            )

        return self


class InvestigationReport(BaseModel):
    """Complete investigation report for one execution."""

    model_config = ConfigDict(extra="forbid")

    execution_id: str
    application: str
    application_version: str

    total_failures: int = Field(ge=0)
    investigated_failures: int = Field(ge=0)
    insufficient_evidence_count: int = Field(ge=0)

    investigations: list[ScenarioInvestigation] = Field(
        default_factory=list
    )
