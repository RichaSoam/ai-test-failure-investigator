from typing import Any, TypedDict

class InvestigationState(TypedDict, total=False):
    """
    Shared state for the LangGraph investigation workflow.

    Nodes read from this state and return only the fields
    they want to update.
    """

    # Execution details
    execution_id: str
    application: str
    application_version: str

    # Original execution data
    execution_summary: dict[str, Any]
    scenarios: list[dict[str, Any]]
    failures: list[dict[str, Any]]

    # Existing analysis
    classifications: list[dict[str, Any]]
    failure_groups: list[dict[str, Any]]
    scenario_comparisons: list[dict[str, Any]]

    # Retrieved evidence
    application_knowledge: list[dict[str, Any]]
    historical_feedback: list[dict[str, Any]]

    # Investigation
    investigations: list[dict[str, Any]]

    # Workflow tracking
    current_step: str
    errors: list[str]
    status: str

    # Configurable input files
    core_analysis_file: str
    classification_file: str
