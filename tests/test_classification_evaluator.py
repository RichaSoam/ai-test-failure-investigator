
import json

import pytest

from src.evaluation.classification_evaluator import (
    normalise_scenario_id,
    normalise_category,
    match_classifications,
    calculate_accuracy,
    calculate_category_metrics,
    generate_confusion_matrix,
    evaluate_classifications,
    save_evaluation_report,
)


def test_normalise_scenario_id():
    assert normalise_scenario_id("login;scn-003") == "SCN-003"
    assert normalise_scenario_id("SCN-003") == "SCN-003"
    assert normalise_scenario_id(" scn-008 ") == "SCN-008"


def test_normalise_category():
    assert normalise_category("synchronization_issue") == "synchronization"
    assert normalise_category("api_backend_issue") == "api_backend"
    assert normalise_category("locator_issue") == "locator"
    assert normalise_category("environment_issue") == "environment"
    assert normalise_category("test_data_issue") == "test_data"
    assert normalise_category("application_defect_issue") == "application_defect"


def test_match_classifications():
    predictions = [
        {"scenario_id": "login;scn-003", "classification": {"category": "locator"}},
        {"scenario_id": "login;scn-008", "classification": {"category": "synchronization"}},
    ]

    expected = [
        {"scenario_id": "SCN-003", "expected_category": "locator_issue"},
        {"scenario_id": "SCN-008", "expected_category": "synchronization_issue"},
    ]

    result = match_classifications(predictions, expected)

    assert len(result["matches"]) == 2
    assert result["missing_predictions"] == []
    assert result["unexpected_predictions"] == []
    assert all(match["correct"] for match in result["matches"])


def test_accuracy():
    matches = [
        {
            "expected_category": "locator",
            "predicted_category": "locator",
            "correct": True,
        },
        {
            "expected_category": "api_backend",
            "predicted_category": "synchronization",
            "correct": False,
        },
        {
            "expected_category": "environment",
            "predicted_category": "environment",
            "correct": True,
        },
        {
            "expected_category": "test_data",
            "predicted_category": "test_data",
            "correct": True,
        },
    ]

    result = calculate_accuracy(matches)

    assert result == 0.75


def test_category_metrics():
    matches = [
        {
            "expected_category": "locator",
            "predicted_category": "locator",
            "correct": True,
        },
        {
            "expected_category": "locator",
            "predicted_category": "synchronization",
            "correct": False,
        },
        {
            "expected_category": "synchronization",
            "predicted_category": "synchronization",
            "correct": True,
        },
    ]

    metrics = calculate_category_metrics(matches)

    assert metrics["locator"]["precision"] == 1.0
    assert metrics["locator"]["recall"] == 0.5
    assert metrics["synchronization"]["recall"] == 1.0


def test_confusion_matrix():
    matches = [
        {
            "expected_category": "locator",
            "predicted_category": "locator",
            "correct": True,
        },
        {
            "expected_category": "locator",
            "predicted_category": "synchronization",
            "correct": False,
        },
        {
            "expected_category": "synchronization",
            "predicted_category": "synchronization",
            "correct": True,
        },
    ]

    matrix = generate_confusion_matrix(matches)

    assert matrix["locator"]["locator"] == 1
    assert matrix["locator"]["synchronization"] == 1
    assert matrix["synchronization"]["synchronization"] == 1


def test_missing_and_unexpected_predictions():
    predictions = [
        {"scenario_id": "login;scn-003", "classification": {"category": "locator"}},
        {"scenario_id": "login;scn-008", "classification": {"category": "synchronization"}},
    ]

    expected = [
        {"scenario_id": "SCN-003", "expected_category": "locator_issue"},
        {"scenario_id": "SCN-013", "expected_category": "environment_issue"},
    ]

    result = match_classifications(predictions, expected)

    assert len(result["matches"]) == 1
    assert result["missing_predictions"] == ["SCN-013"]
    assert result["unexpected_predictions"] == ["SCN-008"]


def test_duplicate_scenario_ids_are_rejected():
    predictions = [
        {"scenario_id": "login;scn-003", "classification": {"category": "locator"}},
        {"scenario_id": "search;scn-003", "classification": {"category": "locator"}},
    ]

    expected = [
        {"scenario_id": "SCN-003", "expected_category": "locator_issue"},
    ]

    with pytest.raises(ValueError, match="Duplicate scenario ID"):
        match_classifications(predictions, expected)


def test_full_evaluation_with_temporary_files(tmp_path):
    predictions = [
        {
            "scenario_id": "login;scn-003",
            "classification": {"category": "locator"},
        },
        {
            "scenario_id": "login;scn-008",
            "classification": {"category": "synchronization"},
        },
    ]

    expected = [
        {"scenario_id": "SCN-003", "expected_category": "locator_issue"},
        {"scenario_id": "SCN-008", "expected_category": "synchronization_issue"},
    ]

    predictions_file = tmp_path / "predictions.json"
    expected_file = tmp_path / "expected.json"
    output_file = tmp_path / "evaluation.json"

    predictions_file.write_text(json.dumps(predictions), encoding="utf-8")
    expected_file.write_text(json.dumps(expected), encoding="utf-8")

    report = evaluate_classifications(
        classification_file=predictions_file,
        expected_file=expected_file,
    )

    assert report["accuracy_percentage"] == 100.0
    assert report["matched_scenarios"] == 2
    assert report["correct_predictions"] == 2
    assert report["incorrect_predictions"] == 0

    save_evaluation_report(report, output_file)

    assert output_file.exists()

    saved_report = json.loads(output_file.read_text(encoding="utf-8"))
    assert saved_report["accuracy_percentage"] == 100.0
