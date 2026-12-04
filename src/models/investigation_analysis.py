from pydantic import BaseModel, ConfigDict, Field


class KnowledgeAssessmentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    relevant: bool
    reason: str
    supports_likely_cause: bool
    contradicts_likely_cause: bool = False


class AlternativeExplanationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    explanation: str
    supporting_evidence: list[str] = Field(default_factory=list)


class FailureEvidenceAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supports_likely_cause: bool
    reason: str


class InvestigationAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    likely_cause: str
    confidence: float = Field(ge=0.0, le=1.0)

    failure_evidence_assessment: FailureEvidenceAssessment

    knowledge_assessment: list[
        KnowledgeAssessmentResult
    ] = Field(default_factory=list)

    alternative_explanations: list[
        AlternativeExplanationResult
    ] = Field(default_factory=list)

    missing_evidence: list[str] = Field(default_factory=list)

    recommended_action: list[str] = Field(default_factory=list)