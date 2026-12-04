from typing import Any

from src.investigation.investigation_state import InvestigationState
from src.knowledge.feedback_store import get_reviewed_feedback


def retrieve_feedback_node(
    state: InvestigationState,
) -> dict[str, Any]:
    """Load human-reviewed feedback for the current application/version."""

    application = state.get("application")
    application_version = state.get("application_version")

    if not application:
        raise ValueError("Application is required for feedback retrieval")

    if not application_version:
        raise ValueError("Application version is required for feedback retrieval")

    feedback_records = get_reviewed_feedback(
        application=application,
        application_version=application_version,
    )

    return {
        "historical_feedback": feedback_records,
        "current_step": "historical_feedback_retrieved",
    }
