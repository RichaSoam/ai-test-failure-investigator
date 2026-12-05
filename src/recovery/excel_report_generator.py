
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from src.recovery.feedback_store import get_all_feedback


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_INPUT_PATH = (
    PROJECT_ROOT / "test_data" / "batch_recovery_review.json"
)
DEFAULT_OUTPUT_PATH = (
    PROJECT_ROOT / "test_data" / "batch_recovery_review.xlsx"
)
DEFAULT_FEEDBACK_DB_PATH = (
    PROJECT_ROOT / "data" / "recovery_approvals.db"
)


HEADER_FILL = PatternFill(
    fill_type="solid",
    fgColor="1F4E78",
)
HEADER_FONT = Font(
    bold=True,
    color="FFFFFF",
)
THIN_BORDER = Border(
    bottom=Side(style="thin", color="D9E2F3")
)


def load_review_report(path: str | Path) -> dict[str, Any]:
    """Load the generated batch recovery review JSON."""

    with open(path, "r", encoding="utf-8") as file:
        report = json.load(file)

    if not isinstance(report, dict):
        raise ValueError("Review report must be a JSON object.")

    if "summary" not in report or "review_items" not in report:
        raise ValueError(
            "Review report must contain summary and review_items."
        )

    if not isinstance(report["review_items"], list):
        raise ValueError("review_items must be a list.")

    return report


def style_worksheet(worksheet, widths=None):
    """Apply common formatting to a worksheet."""

    worksheet.freeze_panes = "A2"
    worksheet.sheet_view.showGridLines = False

    if worksheet.max_row >= 1:
        for cell in worksheet[1]:
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True,
            )

        worksheet.row_dimensions[1].height = 30

    for row in worksheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )
            cell.border = THIN_BORDER

    if worksheet.max_row > 1 and worksheet.max_column > 0:
        worksheet.auto_filter.ref = worksheet.dimensions

    if widths:
        for column, width in widths.items():
            worksheet.column_dimensions[column].width = width
    else:
        for column_cells in worksheet.columns:
            column_letter = get_column_letter(column_cells[0].column)

            max_length = max(
                (len(str(cell.value or "")) for cell in column_cells),
                default=10,
            )

            worksheet.column_dimensions[column_letter].width = min(
                max(max_length + 3, 15),
                55,
            )


def add_overview_sheet(workbook, summary):
    worksheet = workbook.active
    worksheet.title = "Overview"

    worksheet.append(["Metric", "Value"])

    metrics = [
        ("Total recommendations", "total_recommendations"),
        ("Safe to request approval", "safe_to_request_approval"),
        ("Blocked", "blocked"),
        ("Not applicable", "not_applicable"),
        ("Approved", "approved"),
        ("Rejected", "rejected"),
        ("Pending human decisions", "pending_human_decisions"),
        ("Executed retries", "executed_retries"),
    ]

    for label, key in metrics:
        worksheet.append([label, summary.get(key, 0)])

    worksheet.append([])
    worksheet.append(["Execution policy", "Value"])
    worksheet.append([
        "Automatic execution enabled",
        "No",
    ])
    worksheet.append([
        "Human approval means execution",
        "No",
    ])

    style_worksheet(
        worksheet,
        {"A": 38, "B": 30},
    )


def add_approved_sheet(workbook, items):
    worksheet = workbook.create_sheet("Approved")

    headers = [
        "Scenario ID",
        "Scenario Name",
        "Predicted Category",
        "Recovery Action",
        "AI Recommendation Reason",
        "Reviewer",
        "Human Decision Reason",
        "Approval ID",
        "Executed",
    ]
    worksheet.append(headers)

    for item in items:
        approval = item.get("human_approval", {})

        if approval.get("status") != "approved":
            continue

        execution = item.get("execution", {})

        worksheet.append([
            item.get("scenario_id"),
            item.get("scenario_name"),
            item.get("predicted_category"),
            item.get("recovery_action"),
            item.get("reason"),
            approval.get("reviewer"),
            approval.get("reason"),
            approval.get("approval_id"),
            execution.get("executed", False),
        ])

    style_worksheet(worksheet)


def add_rejected_sheet(workbook, items):
    worksheet = workbook.create_sheet("Rejected")

    headers = [
        "Scenario ID",
        "Scenario Name",
        "Predicted Category",
        "Recovery Action",
        "AI Recommendation Reason",
        "Reviewer",
        "Rejection Reason",
        "Approval ID",
    ]
    worksheet.append(headers)

    for item in items:
        approval = item.get("human_approval", {})

        if approval.get("status") != "rejected":
            continue

        worksheet.append([
            item.get("scenario_id"),
            item.get("scenario_name"),
            item.get("predicted_category"),
            item.get("recovery_action"),
            item.get("reason"),
            approval.get("reviewer"),
            approval.get("reason"),
            approval.get("approval_id"),
        ])

    style_worksheet(worksheet)


def add_corrections_sheet(workbook, items):
    worksheet = workbook.create_sheet("Corrections")

    worksheet.append([
        "Scenario ID",
        "Scenario Name",
        "Original AI Category",
        "Corrected Category",
        "Original Recovery Action",
        "Corrected Recovery Action",
        "Correction Reason",
        "Reviewer",
    ])

    correction_count = 0

    for item in items:
        correction = item.get("human_correction")

        if not isinstance(correction, dict):
            continue

        correction_count += 1

        worksheet.append([
            item.get("scenario_id"),
            item.get("scenario_name"),
            item.get("predicted_category"),
            correction.get("corrected_category"),
            item.get("recovery_action"),
            correction.get("corrected_recovery_action"),
            correction.get("reason"),
            correction.get("reviewer"),
        ])

    if correction_count == 0:
        worksheet.append([
            "No explicit human corrections are recorded yet."
        ])

    style_worksheet(worksheet)


def add_manual_actions_sheet(workbook, items):
    worksheet = workbook.create_sheet("Manual Actions")

    headers = [
        "Scenario ID",
        "Scenario Name",
        "Recovery Action",
        "AI Recommendation Reason",
        "Human Decision",
        "Reviewer",
        "Review Reason",
        "Retry Eligibility",
        "Executed",
        "Retry Count",
    ]
    worksheet.append(headers)

    for item in items:
        if item.get("recovery_action") != "manual_investigation":
            continue

        approval = item.get("human_approval", {})
        execution = item.get("execution", {})

        worksheet.append([
            item.get("scenario_id"),
            item.get("scenario_name"),
            item.get("recovery_action"),
            item.get("reason"),
            approval.get("status", "pending"),
            approval.get("reviewer"),
            approval.get("reason"),
            item.get("retry_eligibility"),
            execution.get("executed", False),
            execution.get("retry_count", 0),
        ])

    style_worksheet(worksheet)


def add_learning_feedback_sheet(workbook, items, feedback_records):
    """Add AI recommendations, human decisions and actual QA feedback."""

    worksheet = workbook.create_sheet("Learning Feedback")

    headers = [
        "Scenario ID",
        "Scenario Name",
        "AI Predicted Category",
        "AI Recovery Action",
        "AI Recommendation Reason",
        "Human Decision",
        "Human Reviewer",
        "Human Decision Reason",
        "Approval ID",
        "Actual Failure Category",
        "Actual Finding",
        "Action Taken",
        "Corrected AI Category",
        "QA Outcome",
        "QA Reviewer",
        "Feedback Notes",
        "Feedback ID",
        "Feedback Timestamp",
        "Feedback Status",
    ]

    worksheet.append(headers)

    # Group feedback records by scenario.
    feedback_by_scenario = defaultdict(list)

    for feedback in feedback_records:
        feedback_by_scenario[feedback.scenario_id].append(feedback)

    feedback_count = 0
    awaiting_count = 0

    for item in items:
        scenario_id = item.get("scenario_id")
        approval = item.get("human_approval", {})

        scenario_feedback = feedback_by_scenario.get(
            scenario_id,
            [],
        )

        # Keep scenarios without feedback in the report.
        if not scenario_feedback:
            awaiting_count += 1

            worksheet.append([
                scenario_id,
                item.get("scenario_name"),
                item.get("predicted_category"),
                item.get("recovery_action"),
                item.get("reason"),
                approval.get("status", "pending"),
                approval.get("reviewer"),
                approval.get("reason"),
                approval.get("approval_id"),
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "Awaiting QA outcome",
            ])

            continue

        # One row per feedback submission.
        for feedback in scenario_feedback:
            feedback_count += 1

            worksheet.append([
                scenario_id,
                item.get("scenario_name"),
                item.get("predicted_category"),
                item.get("recovery_action"),
                item.get("reason"),
                approval.get("status", "pending"),
                approval.get("reviewer"),
                approval.get("reason"),
                approval.get("approval_id"),
                feedback.actual_failure_category,
                feedback.actual_finding,
                feedback.action_taken,
                feedback.corrected_ai_category or "",
                feedback.qa_outcome.value,
                feedback.reviewer,
                feedback.feedback_notes or "",
                feedback.feedback_id,
                feedback.created_at.isoformat(),
                "Feedback recorded",
            ])

    style_worksheet(worksheet)

    # Set useful widths for the feedback report.
    widths = {
        "A": 22,
        "B": 30,
        "C": 22,
        "D": 25,
        "E": 45,
        "F": 18,
        "G": 20,
        "H": 35,
        "I": 38,
        "J": 24,
        "K": 45,
        "L": 40,
        "M": 24,
        "N": 20,
        "O": 20,
        "P": 40,
        "Q": 38,
        "R": 28,
        "S": 24,
    }

    for column, width in widths.items():
        worksheet.column_dimensions[column].width = width

    print(f"QA feedback records included: {feedback_count}")
    print(f"Scenarios awaiting QA feedback: {awaiting_count}")


def generate_excel_report(
    input_path: str | Path = DEFAULT_INPUT_PATH,
    output_path: str | Path = DEFAULT_OUTPUT_PATH,
    feedback_db_path: str | Path = DEFAULT_FEEDBACK_DB_PATH,
) -> Path:
    """Generate the formatted Excel workbook using review JSON and QA feedback."""

    report = load_review_report(input_path)

    summary = report["summary"]
    items = report["review_items"]

    # Retrieve persisted QA feedback from SQLite.
    feedback_records = get_all_feedback(feedback_db_path)

    workbook = Workbook()

    add_overview_sheet(workbook, summary)
    add_approved_sheet(workbook, items)
    add_rejected_sheet(workbook, items)
    add_corrections_sheet(workbook, items)
    add_manual_actions_sheet(workbook, items)

    add_learning_feedback_sheet(
        workbook,
        items,
        feedback_records,
    )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    workbook.save(output_path)

    print(f"Excel report generated: {output_path}")
    print(f"Recommendations included: {len(items)}")
    print(f"Approved: {summary.get('approved', 0)}")
    print(f"Rejected: {summary.get('rejected', 0)}")
    print(
        "Pending: "
        f"{summary.get('pending_human_decisions', 0)}"
    )

    return output_path


if __name__ == "__main__":
    generate_excel_report()
