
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
    SafetyStatus,
    evaluate_retry_safety,
)
from src.recovery.approval_manager import (
    record_human_decision,
    get_human_decision,
    is_human_approval_allowed,
)

RECOMMENDATIONS_PATH = (
    PROJECT_ROOT / "test_data" / "recovery_recommendations.json"
)
SAFETY_CONTEXTS_PATH = (
    PROJECT_ROOT / "test_data" / "safety_contexts.json"
)
DB_PATH = PROJECT_ROOT / "data" / "recovery_approvals.db"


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


@st.cache_data
def load_recommendations():
    with open(RECOMMENDATIONS_PATH, encoding="utf-8") as file:
        data = json.load(file)

    items = data["recommendations"]

    return [
        RecoveryRecommendation.model_validate(item)
        for item in items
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


# Load persisted decisions from SQLite.
for recommendation in recommendations:
    saved = get_human_decision(
        recommendation.scenario_id,
        DB_PATH,
    )

    if saved:
        recommendation.approval_status = saved.decision
        recommendation.approved_by = saved.reviewer
        recommendation.approval_reason = saved.reason


# Summary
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

# Filters
actions = sorted({item.recovery_action.value for item in recommendations})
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
        st.write("**Predicted category:**", recommendation.predicted_category)
        st.write("**Recovery action:**", recommendation.recovery_action.value)
        st.write("**Reason:**", recommendation.reason)
        st.write("**Retry eligibility:**", recommendation.retry_eligibility.value)
        st.write("**Investigation status:**", recommendation.investigation_status)

        st.write("**Preconditions:**")
        for condition in recommendation.preconditions:
            st.write(f"- {condition}")

        st.write("**Safety status:**", safety.safety_status.value)

        if safety.checks_passed:
            st.write("Checks passed:")
            for check in safety.checks_passed:
                st.write(f"- {check}")

        if safety.blocking_reasons:
            st.warning("Safety conditions:")
            for reason in safety.blocking_reasons:
                st.write(f"- {reason}")

        st.write(
            "**Human decision:**",
            recommendation.approval_status.value,
        )

        if recommendation.approval_status != ApprovalStatus.PENDING:
            st.info(
                f"Reviewer: {recommendation.approved_by}\n\n"
                f"Reason: {recommendation.approval_reason}"
            )
            continue

        # Rejections may be recorded even if safety is blocked.
        # Approval is possible only when the safety policy allows it.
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
            recommendation.recovery_action != RecoveryAction.RETRY_ONCE
            and recommendation.recovery_action != RecoveryAction.NO_ACTION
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
                except (ValueError, Exception) as exc:
                    st.error(f"Could not record approval: {exc}")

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
                    st.error(f"Could not record rejection: {exc}")

st.divider()
st.caption(
    "Safety checks are deterministic. Human decisions are persisted in SQLite. "
    "No retry execution is implemented in this interface."
)
