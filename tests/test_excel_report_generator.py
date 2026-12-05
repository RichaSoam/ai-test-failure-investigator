import json

import pytest
from openpyxl import load_workbook

from src.recovery.excel_report_generator import (
    generate_excel_report,
    load_review_report,
)


def make_review_item(
    scenario_id,
    status,
    action="manual_investigation",
):
    return {
        "scenario_id": scenario_id,
        "scenario_name": f"Scenario {scenario_id}",
        "predicted_category": "locator",
        "recovery_action": action,
        "reason": "AI recommendation reason",
        "retry_eligibility": "not_eligible",
        "safety": {
            "safety_status": "not_applicable",
            "allowed_for_approval": False,
        },
        "human_approval": {
            "status": status,
            "reviewer": "Test Reviewer" if status != "pending" else None,
            "reason": "Human review reason" if status != "pending" else None,
            "approval_id": f"approval-{scenario_id}" if status != "pending" else None,
        },
        "execution": {
            "executed": False,
            "retry_count": 0,
        },
    }


def make_report():
    items = [
        make_review_item("SCN-001", "approved"),
        make_review_item("SCN-002", "rejected"),
        make_review_item("SCN-003", "pending"),
        make_review_item("SCN-004", "pending", "retry_once"),
    ]

    return {
        "summary": {
            "total_recommendations": 4,
            "safe_to_request_approval": 0,
            "blocked": 0,
            "not_applicable": 4,
            "approved": 1,
            "rejected": 1,
            "pending_human_decisions": 2,
            "executed_retries": 0,
        },
        "review_items": items,
    }


def write_report(tmp_path, report):
    input_path = tmp_path / "batch_recovery_review.json"

    input_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    return input_path


def test_excel_report_creates_all_six_sheets(tmp_path):
    input_path = write_report(tmp_path, make_report())
    output_path = tmp_path / "review.xlsx"

    generate_excel_report(input_path, output_path)

    workbook = load_workbook(output_path, read_only=True)

    assert workbook.sheetnames == [
        "Overview",
        "Approved",
        "Rejected",
        "Corrections",
        "Manual Actions",
        "Learning Feedback",
    ]

    workbook.close()


def test_approved_and_rejected_records_are_separated(tmp_path):
    input_path = write_report(tmp_path, make_report())
    output_path = tmp_path / "review.xlsx"

    generate_excel_report(input_path, output_path)

    workbook = load_workbook(output_path, read_only=True)

    approved = workbook["Approved"]
    rejected = workbook["Rejected"]

    assert approved.max_row == 2
    assert rejected.max_row == 2

    assert approved.cell(row=2, column=1).value == "SCN-001"
    assert rejected.cell(row=2, column=1).value == "SCN-002"

    workbook.close()


def test_manual_actions_contains_only_manual_investigations(tmp_path):
    input_path = write_report(tmp_path, make_report())
    output_path = tmp_path / "review.xlsx"

    generate_excel_report(input_path, output_path)

    workbook = load_workbook(output_path, read_only=True)
    worksheet = workbook["Manual Actions"]

    scenario_ids = [
        worksheet.cell(row=row, column=1).value
        for row in range(2, worksheet.max_row + 1)
    ]

    assert scenario_ids == ["SCN-001", "SCN-002", "SCN-003"]

    workbook.close()


def test_execution_remains_disabled_in_excel(tmp_path):
    input_path = write_report(tmp_path, make_report())
    output_path = tmp_path / "review.xlsx"

    generate_excel_report(input_path, output_path)

    workbook = load_workbook(output_path, read_only=True)

    approved = workbook["Approved"]

    assert approved.cell(row=2, column=9).value is False

    overview = workbook["Overview"]
    overview_values = list(overview.values)

    assert ("Automatic execution enabled", "No") in overview_values
    assert ("Human approval means execution", "No") in overview_values

    workbook.close()


def test_corrections_sheet_handles_no_corrections(tmp_path):
    input_path = write_report(tmp_path, make_report())
    output_path = tmp_path / "review.xlsx"

    generate_excel_report(input_path, output_path)

    workbook = load_workbook(output_path, read_only=True)
    worksheet = workbook["Corrections"]

    assert worksheet.cell(row=2, column=1).value == (
        "No explicit human corrections are recorded yet."
    )

    workbook.close()


def test_learning_feedback_contains_human_review_data(tmp_path):
    input_path = write_report(tmp_path, make_report())
    output_path = tmp_path / "review.xlsx"

    generate_excel_report(input_path, output_path)

    workbook = load_workbook(output_path, read_only=True)
    worksheet = workbook["Learning Feedback"]

    assert worksheet.cell(row=2, column=1).value == "SCN-001"
    assert worksheet.cell(row=2, column=6).value == "approved"
    assert worksheet.cell(row=2, column=7).value == "Test Reviewer"
    assert worksheet.cell(row=2, column=8).value == "Human review reason"
    assert worksheet.cell(row=2, column=10).value is None

    workbook.close()


def test_invalid_report_structure_raises_error(tmp_path):
    input_path = tmp_path / "invalid.json"
    input_path.write_text(
        json.dumps({"unexpected": []}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="summary and review_items"):
        load_review_report(input_path)


def test_invalid_json_raises_error(tmp_path):
    input_path = tmp_path / "invalid.json"
    input_path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        load_review_report(input_path)


def test_excel_generator_creates_output_directory(tmp_path):
    input_path = write_report(tmp_path, make_report())
    output_path = tmp_path / "new_folder" / "review.xlsx"

    generate_excel_report(input_path, output_path)

    assert output_path.exists()
    assert output_path.stat().st_size > 0
