
import json
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.recovery.recovery_models import (
    ApprovalStatus,
    RecoveryAction,
    RecoveryRecommendation,
)
from src.recovery.safety_policy import (
    SafetyContext,
    evaluate_retry_safety,
)
from src.recovery.approval_manager import (
    record_human_decision,
    get_human_decision,
    is_human_approval_allowed,
)
from src.recovery.batch_recovery_workflow import (
    build_batch_recovery_review,
)
from src.recovery.excel_report_generator import (
    generate_excel_report,
)
from src.recovery.feedback_models import QAFeedback, QAOutcome
from src.recovery.feedback_store import (
    save_qa_feedback,
    get_feedback_by_scenario,
    initialise_feedback_store,
)


RECOMMENDATIONS_PATH = (
    PROJECT_ROOT / "test_data" / "recovery_recommendations.json"
)
SAFETY_CONTEXTS_PATH = (
    PROJECT_ROOT / "test_data" / "safety_contexts.json"
)
DB_PATH = PROJECT_ROOT / "data" / "recovery_approvals.db"
BATCH_REVIEW_PATH = (
    PROJECT_ROOT / "test_data" / "batch_recovery_review.json"
)
EXCEL_REPORT_PATH = (
    PROJECT_ROOT / "test_data" / "batch_recovery_review.xlsx"
)


st.set_page_config(
    page_title="AI Test Failure Investigator",
    page_icon="🧪",
    layout="wide",
)

st.title("🧪 AI Test Failure Investigator")
st.subheader("Human Recovery Approval")

st.warning(
    "Review only: this interface records decisions. "
    "It does not execute retries or modify test environments."
)


# Initialise the feedback table before any feedback retrieval.
try:
    initialise_feedback_store(DB_PATH)
except Exception as exc:
    st.error(f"Could not initialise QA feedback storage: {exc}")
    st.stop()


@st.cache_data
def load_recommendations():
    with open(RECOMMENDATIONS_PATH, encoding="utf-8") as file:
        data = json.load(file)

    return [
        RecoveryRecommendation.model_validate(item)
        for item in data["recommendations"]
    ]


@st.cache_data
def load_safety_contexts():
    if not SAFETY_CONTEXTS_PATH.exists():
        return {}

    with open(SAFETY_CONTEXTS_PATH, encoding="utf-8") as file:
        return json.load(file)


try:
    recommendations = load_recommendations()
    safety_contexts_data = load_safety_contexts()
except Exception as exc:
    st.error(f"Could not load recovery data: {exc}")
    st.stop()


# Load persisted human decisions from SQLite.
for recommendation in recommendations:
    saved = get_human_decision(
        recommendation.scenario_id,
        DB_PATH,
    )

    if saved:
        recommendation.approval_status = saved.decision
        recommendation.approved_by = saved.reviewer
        recommendation.approval_reason = saved.reason


# Summary metrics.
total = len(recommendations)

pending = sum(
    item.approval_status == ApprovalStatus.PENDING
    for item in recommendations
)
approved = sum(
    item.approval_status == ApprovalStatus.APPROVED
    for item in recommendations
)
rejected = sum(
    item.approval_status == ApprovalStatus.REJECTED
    for item in recommendations
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total recommendations", total)
col2.metric("Pending", pending)
col3.metric("Approved", approved)
col4.metric("Rejected", rejected)

st.divider()


# Excel review report generation.
st.subheader("Human Review Report")

st.write(
    "Generate an Excel report containing the latest human decisions, "
    "AI recommendations and manual action suggestions."
)

st.info(
    "This report is for QA review and learning feedback. "
    "Human approval does not execute or authorize an automated retry."
)

if st.button(
    "Generate Excel Review Report",
    type="primary",
    key="generate_excel_report",
):
    try:
        build_batch_recovery_review(
            recommendations_path=RECOMMENDATIONS_PATH,
            safety_contexts_path=SAFETY_CONTEXTS_PATH,
            output_path=BATCH_REVIEW_PATH,
            approval_db_path=DB_PATH,
        )

        generate_excel_report(
            input_path=BATCH_REVIEW_PATH,
            output_path=EXCEL_REPORT_PATH,
        )

        with open(EXCEL_REPORT_PATH, "rb") as file:
            excel_data = file.read()

        st.success("Excel review report generated successfully.")

        st.download_button(
            label="Download Excel Review Report",
            data=excel_data,
            file_name="batch_recovery_review.xlsx",
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            key="download_excel_report",
        )

    except Exception as exc:
        st.error(f"Could not generate Excel report: {exc}")


st.divider()


# Filters.
actions = sorted({
    item.recovery_action.value
    for item in recommendations
})
statuses = ["all", "pending", "approved", "rejected"]

filter_col1, filter_col2 = st.columns(2)

with filter_col1:
    selected_action = st.selectbox(
        "Filter by recovery action",
        ["all"] + actions,
    )

with filter_col2:
    selected_status = st.selectbox(
        "Filter by approval status",
        statuses,
    )


filtered = recommendations

if selected_action != "all":
    filtered = [
        item for item in filtered
        if item.recovery_action.value == selected_action
    ]

if selected_status != "all":
    filtered = [
        item for item in filtered
        if item.approval_status.value == selected_status
    ]

st.write(f"Showing {len(filtered)} recommendations")


# Display recommendations.
for recommendation in filtered:

    context_data = safety_contexts_data.get(
        recommendation.scenario_id,
        {},
    )

    context = SafetyContext.model_validate(context_data)
    safety = evaluate_retry_safety(recommendation, context)

    with st.expander(
        f"{recommendation.scenario_id} — "
        f"{recommendation.scenario_name}"
    ):

        # AI recommendation details.
        st.write(
            "**Predicted category:**",
            recommendation.predicted_category,
        )
        st.write(
            "**Recovery action:**",
            recommendation.recovery_action.value,
        )
        st.write("**Reason:**", recommendation.reason)
        st.write(
            "**Retry eligibility:**",
            recommendation.retry_eligibility.value,
        )
        st.write(
            "**Investigation status:**",
            recommendation.investigation_status,
        )

        st.write("**Preconditions:**")
        for condition in recommendation.preconditions:
            st.write(f"- {condition}")

        # Safety evaluation.
        st.write("**Safety status:**", safety.safety_status.value)

        if safety.checks_passed:
            st.write("Checks passed:")
            for check in safety.checks_passed:
                st.write(f"- {check}")

        if safety.blocking_reasons:
            st.warning("Safety conditions:")
            for reason in safety.blocking_reasons:
                st.write(f"- {reason}")

        # Existing human decision.
        st.write(
            "**Human decision:**",
            recommendation.approval_status.value,
        )

        if recommendation.approval_status != ApprovalStatus.PENDING:
            st.info(
                f"Reviewer: {recommendation.approved_by}\n\n"
                f"Reason: {recommendation.approval_reason}"
            )

        # -----------------------------------------
        # QA Investigation Feedback
        # -----------------------------------------
        st.divider()
        st.subheader("Record QA Investigation Feedback")

        existing_feedback = get_feedback_by_scenario(
            recommendation.scenario_id,
            DB_PATH,
        )

        st.caption(
            f"Existing QA feedback records: {len(existing_feedback)}"
        )

        if existing_feedback:
            with st.expander("View previous QA feedback"):
                for record in existing_feedback:
                    st.write(
                        f"**Reviewer:** {record.reviewer}"
                    )
                    st.write(
                        f"**Actual category:** "
                        f"{record.actual_failure_category}"
                    )
                    st.write(
                        f"**Finding:** {record.actual_finding}"
                    )
                    st.write(
                        f"**Action taken:** {record.action_taken}"
                    )
                    st.write(
                        f"**QA outcome:** {record.qa_outcome.value}"
                    )
                    st.write(
                        f"**Corrected AI category:** "
                        f"{record.corrected_ai_category or 'Not corrected'}"
                    )
                    st.write(
                        f"**Notes:** {record.feedback_notes or 'None'}"
                    )
                    st.write(
                        f"**Recorded at:** {record.created_at}"
                    )
                    st.divider()

        categories = [
            "locator",
            "synchronization",
            "api_backend",
            "environment",
            "test_data",
            "application_defect",
        ]

        with st.form(
            key=f"feedback_form_{recommendation.scenario_id}"
        ):

            actual_category = st.selectbox(
                "Actual failure category",
                categories,
                key=f"actual_category_{recommendation.scenario_id}",
            )

            actual_finding = st.text_area(
                "What did QA discover?",
                key=f"actual_finding_{recommendation.scenario_id}",
            )

            action_taken = st.text_area(
                "Action taken",
                key=f"action_taken_{recommendation.scenario_id}",
            )

            qa_outcome = st.selectbox(
                "QA outcome",
                [outcome.value for outcome in QAOutcome],
                key=f"qa_outcome_{recommendation.scenario_id}",
            )

            corrected_category = st.selectbox(
                "Corrected AI category (optional)",
                ["Not corrected"] + categories,
                key=f"corrected_category_{recommendation.scenario_id}",
            )

            feedback_reviewer = st.text_input(
                "QA reviewer",
                key=f"feedback_reviewer_{recommendation.scenario_id}",
            )

            feedback_notes = st.text_area(
                "Additional feedback (optional)",
                key=f"feedback_notes_{recommendation.scenario_id}",
            )

            submit_feedback = st.form_submit_button(
                "Save QA Feedback"
            )

            if submit_feedback:

                if not actual_finding.strip():
                    st.error("Please enter what QA discovered.")

                elif not action_taken.strip():
                    st.error("Please enter the action taken.")

                elif not feedback_reviewer.strip():
                    st.error("QA reviewer name is required.")

                else:
                    try:
                        feedback = QAFeedback(
                            scenario_id=recommendation.scenario_id,
                            actual_failure_category=actual_category,
                            actual_finding=actual_finding.strip(),
                            action_taken=action_taken.strip(),
                            qa_outcome=QAOutcome(qa_outcome),
                            corrected_ai_category=(
                                None
                                if corrected_category == "Not corrected"
                                else corrected_category
                            ),
                            reviewer=feedback_reviewer.strip(),
                            feedback_notes=feedback_notes.strip() or None,
                        )

                        save_qa_feedback(
                            feedback=feedback,
                            db_path=DB_PATH,
                        )

                        st.success(
                            "QA feedback saved successfully."
                        )
                        st.rerun()

                    except Exception as exc:
                        st.error(
                            f"Could not save QA feedback: {exc}"
                        )

        # -----------------------------------------
        # Human Approval / Rejection
        # -----------------------------------------

        # Already reviewed recommendations can still receive
        # QA feedback, but cannot be reviewed again here.
        if recommendation.approval_status != ApprovalStatus.PENDING:
            continue

        reviewer = st.text_input(
            "Reviewer name",
            key=f"reviewer_{recommendation.scenario_id}",
        )

        reason = st.text_area(
            "Decision reason",
            key=f"reason_{recommendation.scenario_id}",
        )

        col_approve, col_reject = st.columns(2)

        approval_allowed = is_human_approval_allowed(
            recommendation,
            safety,
        )

        if (
            recommendation.recovery_action
            not in (
                RecoveryAction.RETRY_ONCE,
                RecoveryAction.NO_ACTION,
            )
        ):
            st.info(
                "Approval confirms human acceptance of this recommendation. "
                "It does not authorize automated execution."
            )

        with col_approve:
            if st.button(
                "Approve recommendation",
                key=f"approve_{recommendation.scenario_id}",
                disabled=not approval_allowed,
            ):
                try:
                    record_human_decision(
                        recommendation=recommendation,
                        safety_evaluation=safety,
                        decision=ApprovalStatus.APPROVED,
                        reviewer=reviewer,
                        reason=reason,
                        db_path=DB_PATH,
                    )
                    st.success("Approval recorded.")
                    st.rerun()

                except Exception as exc:
                    st.error(
                        f"Could not record approval: {exc}"
                    )

        with col_reject:
            if st.button(
                "Reject",
                key=f"reject_{recommendation.scenario_id}",
            ):
                try:
                    record_human_decision(
                        recommendation=recommendation,
                        safety_evaluation=safety,
                        decision=ApprovalStatus.REJECTED,
                        reviewer=reviewer,
                        reason=reason,
                        db_path=DB_PATH,
                    )
                    st.success("Rejection recorded.")
                    st.rerun()

                except Exception as exc:
                    st.error(
                        f"Could not record rejection: {exc}"
                    )


st.divider()

st.caption(
    "Safety checks are deterministic. Human decisions and QA feedback "
    "are persisted in SQLite. No retry execution is implemented "
    "in this interface."
)
