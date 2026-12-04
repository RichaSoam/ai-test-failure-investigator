import pytest

from src.investigation.investigation_processor import (
    assign_investigation_status,
)
from src.models.investigation_models import ScenarioInvestigation


def make_investigation(evidence_types, likely_cause="Possible timing issue"):
    evidence = [
        {
            "source": evidence_type,
            "description": f"Evidence from {evidence_type}",
            "evidence_type": evidence_type,
        }
        for evidence_type in evidence_types
    ]

    knowledge_assessment = []

    if "application_knowledge" in evidence_types:
        knowledge_assessment.append({
            "source": "application_knowledge",
            "relevant": True,
            "reason": "The document describes the same application behaviour.",
            "supports_likely_cause": True,
            "contradicts_likely_cause": False,
        })

    return ScenarioInvestigation(
        scenario_id="login;scn-003",
        scenario_name="Valid login",
        predicted_category="synchronization",
        likely_cause=likely_cause,
        confidence=0.75,
        evidence=evidence,
        knowledge_assessment=knowledge_assessment,
        investigation_status="insufficient_evidence",
    )


def test_failure_and_application_knowledge_identify_likely_cause():
    investigation = make_investigation([
        "failure_report",
        "application_knowledge",
    ])

    result = assign_investigation_status(investigation)

    assert result.investigation_status == "likely_cause_identified"
    assert result.root_cause_confirmed is False


def test_historical_feedback_alone_is_insufficient_evidence():
    investigation = make_investigation([
        "failure_report",
        "historical_feedback",
    ])

    result = assign_investigation_status(investigation)

    assert result.investigation_status == "insufficient_evidence"
    assert result.root_cause_confirmed is False


def test_missing_likely_cause_is_insufficient():
    investigation = make_investigation([
        "failure_report",
        "application_knowledge",
    ], likely_cause="")

    result = assign_investigation_status(investigation)

    assert result.investigation_status == "insufficient_evidence"


def test_root_cause_is_never_confirmed_by_current_poc_policy():
    investigation = make_investigation([
        "failure_report",
        "application_knowledge",
        "historical_feedback",
    ])

    investigation.root_cause_confirmed = False

    result = assign_investigation_status(investigation)

    assert result.root_cause_confirmed is False
    assert result.investigation_status == "likely_cause_identified"

def test_irrelevant_knowledge_is_insufficient_evidence():
    investigation = make_investigation([
        "failure_report",
        "application_knowledge",
    ])

    investigation.knowledge_assessment[0].relevant = False
    investigation.knowledge_assessment[0].supports_likely_cause = False

    result = assign_investigation_status(investigation)

    assert result.investigation_status == "insufficient_evidence"
    assert result.root_cause_confirmed is False    

def test_contradictory_knowledge_is_insufficient_evidence():
    investigation = make_investigation([
        "failure_report",
        "application_knowledge",
    ])

    investigation.knowledge_assessment[0].contradicts_likely_cause = True
    investigation.knowledge_assessment[0].supports_likely_cause = False

    result = assign_investigation_status(investigation)

    assert result.investigation_status == "insufficient_evidence"
    assert result.root_cause_confirmed is False
