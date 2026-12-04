
import pytest
from pydantic import ValidationError

from src.models.investigation_models import (
    EvidenceItem,
    ScenarioInvestigation,
    InvestigationReport,
)


def test_valid_evidence_item():
    evidence = EvidenceItem(
        source="known_defects.pdf",
        description="Intermittent login button availability is documented.",
        application="app_a",
        version="2.1",
        page_number=2,
        evidence_type="application_knowledge",
    )

    assert evidence.source == "known_defects.pdf"


def test_investigation_confidence_must_be_between_zero_and_one():
    with pytest.raises(ValidationError):
        ScenarioInvestigation(
            scenario_id="login;scn-003",
            scenario_name="Valid login",
            predicted_category="synchronization",
            likely_cause="Possible timing issue",
            confidence=1.5,
            recommended_action="Review synchronization behaviour",
            investigation_status="investigated",
        )


def test_root_cause_is_not_confirmed_by_default():
    result = ScenarioInvestigation(
        scenario_id="login;scn-003",
        scenario_name="Valid login",
        predicted_category="synchronization",
        likely_cause="Possible timing issue",
        confidence=0.75,
        recommended_action="Review the login button wait behaviour",
        investigation_status="likely_cause_identified",
    )

    assert result.root_cause_confirmed is False


def test_investigation_report():
    report = InvestigationReport(
        execution_id="EXEC-001",
        application="app_a",
        application_version="2.1",
        total_failures=1,
        investigated_failures=1,
        insufficient_evidence_count=0,
        investigations=[],
    )

    assert report.total_failures == 1


def test_invalid_investigation_status():
    with pytest.raises(ValidationError):
        ScenarioInvestigation(
            scenario_id="login;scn-003",
            scenario_name="Valid login",
            predicted_category="synchronization",
            likely_cause="Possible timing issue",
            confidence=0.75,
            recommended_action="Review the login button wait behaviour",
            investigation_status="completed",
        )
