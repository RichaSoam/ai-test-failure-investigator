
from src.analysis.scenario_comparator import (
    calculate_similarity,
    compare_scenarios,
    normalise_text,
)


def test_normalise_text():
    result = normalise_text("Login with Valid Credentials")

    assert result == {"login", "valid", "credentials"}


def test_calculate_similarity():
    similarity = calculate_similarity(
        "Search product by ID",
        "Search product by name",
    )

    assert similarity > 0
    assert similarity <= 1


def test_same_feature_strong_match():
    scenarios = [
        {
            "scenario_id": "SCN-027",
            "scenario": "Search product by name",
            "feature": "Search",
            "status": "passed",
        },
        {
            "scenario_id": "SCN-028",
            "scenario": "Search product by ID",
            "feature": "Search",
            "status": "failed",
        },
    ]

    results = compare_scenarios(scenarios)

    assert len(results) == 1

    comparison = results[0]

    assert comparison["strong_match_count"] == 1
    assert comparison["feature_context_match_count"] == 0
    assert comparison["cross_feature_match_count"] == 0


def test_same_feature_context_match():
    scenarios = [
        {
            "scenario_id": "SCN-001",
            "scenario": "Login with valid credentials",
            "feature": "User Login",
            "status": "passed",
        },
        {
            "scenario_id": "SCN-008",
            "scenario": "Logout successfully",
            "feature": "User Login",
            "status": "failed",
        },
    ]

    results = compare_scenarios(scenarios)

    comparison = results[0]

    assert comparison["strong_match_count"] == 0
    assert comparison["feature_context_match_count"] == 1
    assert comparison["cross_feature_match_count"] == 0


def test_cross_feature_match():
    scenarios = [
        {
            "scenario_id": "SCN-001",
            "scenario": "Search product by name",
            "feature": "Product Search",
            "status": "passed",
        },
        {
            "scenario_id": "SCN-050",
            "scenario": "Search product by ID",
            "feature": "Inventory Search",
            "status": "failed",
        },
    ]

    results = compare_scenarios(scenarios)

    comparison = results[0]

    assert comparison["strong_match_count"] == 0
    assert comparison["feature_context_match_count"] == 0
    assert comparison["cross_feature_match_count"] == 1


def test_unrelated_scenarios_are_not_matched():
    scenarios = [
        {
            "scenario_id": "SCN-001",
            "scenario": "Login with valid credentials",
            "feature": "User Login",
            "status": "passed",
        },
        {
            "scenario_id": "SCN-050",
            "scenario": "Generate monthly financial report",
            "feature": "Reports",
            "status": "failed",
        },
    ]

    results = compare_scenarios(scenarios)

    comparison = results[0]

    assert comparison["total_related_passed"] == 0
    assert comparison["comparison_status"] == (
        "no_related_passed_evidence_found"
    )


def test_passed_scenarios_are_not_compared_as_failures():
    scenarios = [
        {
            "scenario_id": "SCN-001",
            "scenario": "Login with valid credentials",
            "feature": "User Login",
            "status": "passed",
        }
    ]

    results = compare_scenarios(scenarios)

    assert results == []
