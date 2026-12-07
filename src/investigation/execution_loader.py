import json
from pathlib import Path
from typing import Any

from src.investigation.investigation_state import InvestigationState


ROOT_DIR = Path(__file__).resolve().parents[2]
CORE_ANALYSIS_FILE = ROOT_DIR / "test_data" / "core_analysis.json"


def load_execution_analysis(
    file_path: Path = CORE_ANALYSIS_FILE,
) -> dict[str, Any]:
    """Load and validate the existing Stage 6 analysis output."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"Core analysis file not found: {file_path}"
        )

    with file_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    required_keys = {
        "execution_id",
        "execution_summary",
        "failure_grouping",
        "passed_failed_comparison",
    }

    missing_keys = required_keys - data.keys()

    if missing_keys:
        raise ValueError(
            f"Core analysis is missing required keys: {sorted(missing_keys)}"
        )

    return data


def load_execution_node(
    state: InvestigationState,
) -> dict[str, Any]:
    """
    LangGraph node:
    Loads Stage 6 analysis and updates shared workflow state.
    """

    file_path = Path(
        state.get("core_analysis_file", str(CORE_ANALYSIS_FILE))
    )

    data = load_execution_analysis(file_path)

    failure_grouping = data["failure_grouping"]
    comparison = data["passed_failed_comparison"]

    return {
        "execution_id": data["execution_id"],
        "execution_summary": data["execution_summary"],
        "failure_groups": failure_grouping.get("groups", []),
        "scenario_comparisons": comparison.get(
            "comparisons", []
        ),
        "current_step": "execution_analysis_loaded",
        "status": "in_progress",
    }
