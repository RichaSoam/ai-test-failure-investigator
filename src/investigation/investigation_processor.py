
import logging
from typing import Any

from src.investigation.react_agent import build_react_agent
from src.llm.llm_factory import build_llm
from src.models.investigation_models import (
    ScenarioInvestigation,
    EvidenceItem,
    EvidenceAssessment,
    AlternativeExplanation,
)
from src.models.investigation_analysis import InvestigationAnalysis


logger = logging.getLogger(__name__)


def assign_investigation_status(
    investigation: ScenarioInvestigation,
) -> ScenarioInvestigation:
    """
    Assign investigation status using direct failure evidence,
    assessed application knowledge, and contradictory evidence.

    This POC identifies likely causes but does not independently
    confirm root causes.
    """

    has_failure_report = any(
        item.evidence_type == "failure_report"
        for item in investigation.evidence
    )

    has_likely_cause = bool(
        investigation.likely_cause
        and investigation.likely_cause.strip()
    )

    relevant_assessments = [
        item
        for item in investigation.knowledge_assessment
        if item.relevant
    ]

    has_supporting_knowledge = any(
        item.supports_likely_cause
        and not item.contradicts_likely_cause
        for item in relevant_assessments
    )

    has_contradicting_knowledge = any(
        item.contradicts_likely_cause
        for item in relevant_assessments
    )

    has_supporting_failure_evidence = bool(
        investigation.cause_supporting_evidence
    )

    if (
        has_failure_report
        and has_likely_cause
        and not has_contradicting_knowledge
        and (
            has_supporting_failure_evidence
            or has_supporting_knowledge
        )
    ):
        investigation.investigation_status = (
            "likely_cause_identified"
        )
    else:
        investigation.investigation_status = (
            "insufficient_evidence"
        )

    # Independent verification is not implemented in this POC.
    investigation.root_cause_confirmed = False

    return investigation


def validate_knowledge_assessments(
    investigation: ScenarioInvestigation,
    knowledge_records: list[dict],
) -> None:
    """Ensure every distinct retrieved document has an assessment."""

    expected_sources = {
        document.get("source_file")
        for document in knowledge_records
        if document.get("source_file")
    }

    assessed_sources = {
        assessment.source
        for assessment in investigation.knowledge_assessment
    }

    missing_sources = expected_sources - assessed_sources

    if missing_sources:
        raise ValueError(
            "Incomplete knowledge assessment. Missing assessments for: "
            + ", ".join(sorted(missing_sources))
        )


def build_evidence_items(
    classification: dict,
    knowledge_records: list[dict],
    historical_feedback: list[dict],
) -> list[EvidenceItem]:
    """
    Build evidence using original source records, not LLM-generated
    evidence metadata.
    """

    evidence = []

    # Original Cucumber failure evidence
    failure_evidence = classification.get("evidence", [])

    if isinstance(failure_evidence, str):
        failure_evidence = [failure_evidence]

    for item in failure_evidence:
        if isinstance(item, str) and item.strip():
            evidence.append(
                EvidenceItem(
                    source="Cucumber failure report",
                    description=item,
                    evidence_type="failure_report",
                )
            )

    # Retrieved application knowledge
    for document in knowledge_records:
        evidence.append(
            EvidenceItem(
                source=document.get("source_file") or "Unknown source",
                description=(
                    document.get("content")
                    or document.get("chunk_text")
                    or ""
                ),
                application=document.get("application"),
                version=document.get("version"),
                page_number=document.get("page_number"),
                evidence_type="application_knowledge",
            )
        )

    # Historical human-reviewed feedback
    # These field names match the investigation_feedback database table.
    for feedback in historical_feedback:
        description_parts = [
            f"Scenario: {feedback.get('scenario_id')}",
            f"AI predicted category: {feedback.get('ai_predicted_category')}",
            f"Human corrected category: {feedback.get('human_corrected_category')}",
            f"Review notes: {feedback.get('review_notes')}",
            f"AI recommendation: {feedback.get('ai_recommendation')}",
            f"Human decision: {feedback.get('human_decision')}",
            f"Rerun outcome: {feedback.get('rerun_outcome')}",
        ]

        description = "; ".join(
            part for part in description_parts
            if part and not part.endswith(": None")
        )

        evidence.append(
            EvidenceItem(
                source="Historical human-reviewed feedback",
                description=description,
                application=feedback.get("application"),
                version=feedback.get("application_version"),
                evidence_type="historical_feedback",
            )
        )

    return evidence


def investigate_scenario(
    classification_record: dict[str, Any],
    application: str,
    application_version: str,
    knowledge_records: list[dict[str, Any]],
    historical_feedback: list[dict[str, Any]],
) -> dict[str, Any]:

    classification = classification_record["classification"]
    scenario_id = classification_record["scenario_id"]

    scenario_name = classification_record.get(
        "scenario", "Unknown scenario"
    )

    feature = classification_record.get("feature", "")

    # ---------------------------------------------------------
    # 1. Run the ReAct investigation agent
    # ---------------------------------------------------------

    prompt = f"""
Investigate this failed Ruby Cucumber automation scenario.

APPLICATION CONTEXT
Application: {application}
Application version: {application_version}
Feature: {feature}

SCENARIO DETAILS
Scenario ID: {scenario_id}
Scenario name: {scenario_name}

INITIAL AI CLASSIFICATION
{classification}

RETRIEVED APPLICATION KNOWLEDGE
{knowledge_records}

HISTORICAL HUMAN-REVIEWED FEEDBACK
{historical_feedback}

INVESTIGATION RULES

1. Treat the initial AI classification as a hypothesis.
2. Use application knowledge relevant to this application and version.
3. Distinguish historical human corrections from current evidence.
4. Historical feedback does not prove the current root cause.
5. Consider alternative explanations when evidence is incomplete.
6. Never invent application behaviour, defects, locators or root causes.
7. Identify missing evidence explicitly.
8. Do not execute tests or recommend automatic reruns.
9. Never claim root cause is confirmed without conclusive evidence.
10. Use available read-only tools when additional evidence is required.

Provide a clear investigation of this scenario.
"""

    agent = build_react_agent()

    response = agent.invoke(
        {
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
    )

    messages = response.get("messages", [])

    final_message = next(
        (
            message
            for message in reversed(messages)
            if getattr(message, "type", None) == "ai"
            and not getattr(message, "tool_calls", None)
        ),
        None,
    )

    if final_message is None:
        raise ValueError(
            f"No final investigation response for {scenario_id}"
        )

    content = final_message.content

    if isinstance(content, list):
        content = "\n".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict) and item.get("text")
        )

    if not isinstance(content, str) or not content.strip():
        raise ValueError(
            f"Empty investigation response for {scenario_id}"
        )

    # ---------------------------------------------------------
    # 2. Request structured analysis
    # ---------------------------------------------------------

    required_knowledge_sources = sorted({
    document.get("source_file")
    for document in knowledge_records
    if document.get("source_file")
})

    # Keep at most two excerpts per source file.
    # Retriever ordering is preserved.
    knowledge_by_source = {}

    for record in knowledge_records:
        source = record.get("source_file")

        if not source:
            continue

        snippet = (record.get("content") or "").strip()

        if snippet:
            knowledge_by_source.setdefault(source, [])

            if len(knowledge_by_source[source]) < 2:
                knowledge_by_source[source].append(snippet[:450])

    compact_knowledge = [
        {
            "source_file": source,
            "content": "\n".join(chunks)
        }
        for source, chunks in sorted(knowledge_by_source.items())
    ]

    compact_investigation = str(content or "")[:3500]


    analysis_prompt = f"""
Return a JSON object matching the InvestigationAnalysis schema.

SCENARIO
ID: {scenario_id}
Name: {scenario_name}
Predicted category: {classification.get("category", "unknown")}
Application: {application}
Version: {application_version}

INVESTIGATION
{compact_investigation}

ORIGINAL CLASSIFICATION EVIDENCE
{classification.get("evidence", [])}

RETRIEVED APPLICATION KNOWLEDGE
{compact_knowledge}

HISTORICAL HUMAN-REVIEWED FEEDBACK
Do not repeat historical feedback here.
It was already supplied to the investigation stage.

FAILURE EVIDENCE ASSESSMENT
- Assess the original Cucumber exception and stack trace separately.
- Explain what the failure directly establishes.
- State whether it supports the immediate failure mechanism in likely_cause.
- Explain what underlying trigger remains unknown.
- Do not infer the underlying trigger without evidence.

KNOWLEDGE ASSESSMENT
1. Return exactly one entry for every distinct source_file in the authoritative list.
2. Use the exact source filename.
3. Assess relevance using the retrieved content.
4. A relevant document does not necessarily support the likely cause.
5. Set supports_likely_cause or contradicts_likely_cause to true
   only when the document provides evidence.
6. Mark unrelated documents as not relevant.
7. Never invent document content.
8. If the authoritative list is empty, return an empty list.

RULES
- Treat classification as a hypothesis.
- Keep historical feedback separate from application knowledge.
- Historical feedback alone does not prove the current cause.
- State missing evidence explicitly.
- likely_cause must describe a specific failure mechanism,
  not just a classification label.
- Do not claim root cause confirmation.
- Recommended actions must be a list of strings.
- Confidence must be between 0.0 and 1.0.
- Return JSON only, without Markdown fences.

JSON SCHEMA
{InvestigationAnalysis.model_json_schema()}
"""

    analysis_llm = build_llm()

    logger.info(
        "Analysis prompt: scenario=%s, characters=%s",
        scenario_id,
        len(analysis_prompt),
    )

    analysis_response = analysis_llm.invoke(analysis_prompt)

    logger.info(
        "Analysis token usage: %s",
        getattr(analysis_response, "usage_metadata", None)
        or (
            getattr(analysis_response, "response_metadata", {}) or {}
            ).get("token_usage"),
    )

    analysis_content = analysis_response.content

    if isinstance(analysis_content, list):
        analysis_content = "".join(
            item.get("text", "")
            for item in analysis_content
            if isinstance(item, dict) and item.get("text")
        )

    if (
        not isinstance(analysis_content, str)
        or not analysis_content.strip()
    ):
        raise ValueError(
            f"Empty structured analysis response for {scenario_id}"
        )

    analysis = InvestigationAnalysis.model_validate_json(
        analysis_content
    )

    logger.debug(
        "Structured analysis for %s:\n%s",
        scenario_id,
        analysis.model_dump_json(indent=2),
    )

    # ---------------------------------------------------------
    # 3. Assemble evidence from original source records
    # ---------------------------------------------------------

    evidence_items = build_evidence_items(
        classification=classification,
        knowledge_records=knowledge_records,
        historical_feedback=historical_feedback,
    )

    # ---------------------------------------------------------
    # 4. Convert LLM assessments to final model objects
    # ---------------------------------------------------------

    knowledge_assessments = [
        EvidenceAssessment(**item.model_dump())
        for item in analysis.knowledge_assessment
    ]

    alternative_explanations = [
        AlternativeExplanation(**item.model_dump())
        for item in analysis.alternative_explanations
    ]

    # ---------------------------------------------------------
    # 5. Assemble final investigation
    # ---------------------------------------------------------

    investigation = ScenarioInvestigation(
        scenario_id=scenario_id,
        scenario_name=scenario_name,
        predicted_category=classification.get(
            "category", "unknown"
        ),
        likely_cause=analysis.likely_cause,
        confidence=analysis.confidence,
        evidence=evidence_items,
        knowledge_assessment=knowledge_assessments,
        alternative_explanations=alternative_explanations,
        missing_evidence=analysis.missing_evidence,
        recommended_action=analysis.recommended_action,
        investigation_status="insufficient_evidence",
        root_cause_confirmed=False,
    )

    # ---------------------------------------------------------
    # 6. Preserve direct failure evidence
    # ---------------------------------------------------------

    investigation.cause_supporting_evidence = []

    if analysis.failure_evidence_assessment.supports_likely_cause:
        investigation.cause_supporting_evidence.append(
            "Cucumber failure report: "
            + analysis.failure_evidence_assessment.reason
        )

    # ---------------------------------------------------------
    # 7. Validate knowledge assessments
    # ---------------------------------------------------------

    validate_knowledge_assessments(
        investigation,
        knowledge_records,
    )

    # ---------------------------------------------------------
    # 8. Add knowledge support and contradictions
    # ---------------------------------------------------------

    knowledge_support = [
        f"{item.source}: {item.reason}"
        for item in investigation.knowledge_assessment
        if item.relevant
        and item.supports_likely_cause
        and not item.contradicts_likely_cause
    ]

    knowledge_contradictions = [
        f"{item.source}: {item.reason}"
        for item in investigation.knowledge_assessment
        if item.relevant and item.contradicts_likely_cause
    ]

    # IMPORTANT:
    # Extend the direct failure evidence list.
    # Do not replace it with the knowledge evidence list.
    investigation.cause_supporting_evidence.extend(
        knowledge_support
    )

    investigation.cause_contradicting_evidence = (
        knowledge_contradictions
    )

    # ---------------------------------------------------------
    # 9. Apply deterministic status policy
    # ---------------------------------------------------------

    investigation = assign_investigation_status(investigation)

    logger.debug(
        "Final investigation for %s:\n%s",
        scenario_id,
        investigation.model_dump_json(indent=2),
    )

    return investigation.model_dump()
