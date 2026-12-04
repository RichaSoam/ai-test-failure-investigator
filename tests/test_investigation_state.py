
from src.investigation.investigation_state import InvestigationState


def test_investigation_state_accepts_execution_data():
    state: InvestigationState = {
        "execution_id": "EXEC-001",
        "application": "app_a",
        "application_version": "2.1",
        "failures": [
            {
                "scenario_id": "login;scn-003",
                "scenario": "Valid login",
            }
        ],
        "status": "started",
    }

    assert state["execution_id"] == "EXEC-001"
    assert state["application"] == "app_a"
    assert len(state["failures"]) == 1


def test_investigation_state_accepts_partial_updates():
    state: InvestigationState = {
        "current_step": "knowledge_retrieved",
        "application_knowledge": [],
    }

    assert state["current_step"] == "knowledge_retrieved"
    assert state["application_knowledge"] == []
