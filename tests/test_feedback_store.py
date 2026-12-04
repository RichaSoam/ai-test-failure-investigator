import pytest

from src.knowledge.feedback_store import (
    create_tables,
    save_feedback,
    get_feedback_by_scenario,
    get_reviewed_feedback,
)


@pytest.fixture(autouse=True)
def setup_database():
    create_tables()


def test_save_and_retrieve_feedback():
    save_feedback(
        execution_id="EXEC-TEST-101",
        scenario_id="test;scn-001",
        application="app_a",
        application_version="2.1",
        ai_predicted_category="locator",
        human_corrected_category="synchronization",
        human_reviewed=True,
    )

    results = get_feedback_by_scenario("test;scn-001")

    assert len(results) >= 1
    assert results[0]["ai_predicted_category"] == "locator"
    assert results[0]["human_corrected_category"] == "synchronization"


def test_retrieve_only_reviewed_feedback():
    save_feedback(
        execution_id="EXEC-TEST-102",
        scenario_id="test;scn-002",
        application="app_a",
        application_version="2.1",
        ai_predicted_category="environment",
        human_corrected_category="environment",
        human_reviewed=True,
    )

    results = get_reviewed_feedback("app_a", "2.1")

    assert all(record["human_reviewed"] == 1 for record in results)
    assert all(
        record["human_corrected_category"] is not None
        for record in results
    )


def test_application_feedback_isolation():
    save_feedback(
        execution_id="EXEC-TEST-103",
        scenario_id="test;scn-003",
        application="app_b",
        application_version="4.0",
        ai_predicted_category="api_backend",
        human_corrected_category="api_backend",
        human_reviewed=True,
    )

    results = get_reviewed_feedback("app_a", "2.1")

    assert all(record["application"] == "app_a" for record in results)


def test_unreviewed_feedback_is_excluded():
    save_feedback(
        execution_id="EXEC-TEST-104",
        scenario_id="test;scn-004",
        application="app_a",
        application_version="2.1",
        ai_predicted_category="locator",
        human_reviewed=False,
    )

    results = get_reviewed_feedback("app_a", "2.1")

    assert all(record["scenario_id"] != "test;scn-004" for record in results)