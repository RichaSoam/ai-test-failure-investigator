import json
from pathlib import Path
from typing import Any

from src.investigation.investigation_state import InvestigationState


ROOT_DIR = Path(__file__).resolve().parents[2]
CLASSIFICATION_FILE = (
    ROOT_DIR / "test_data" / "classification_results.json"
)


def load_classifications(
    file_path: Path = CLASSIFICATION_FILE,
) -> list[dict[str, Any]]:
    """Load and validate Stage 4 classification results."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"Classification file not found: {file_path}"
        )

    with file_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError("Classification results must be a JSON list")

    for index, record in enumerate(data):
        if not isinstance(record, dict):
            raise ValueError(
                f"Classification record {index} must be an object"
            )

        required_keys = {"execution_id", "scenario_id", "classification"}
        missing_keys = required_keys - record.keys()

        if missing_keys:
            raise ValueError(
                f"Classification record {index} is missing: "
                f"{sorted(missing_keys)}"
            )

        classification = record["classification"]

        if not isinstance(classification, dict):
            raise ValueError(
                f"Classification for {record['scenario_id']} must be an object"
            )

        if "category" not in classification or "confidence" not in classification:
            raise ValueError(
                f"Classification for {record['scenario_id']} "
                "must contain category and confidence"
            )

    return data


def load_classifications_node(
    state: InvestigationState,
) -> dict[str, Any]:
    """LangGraph node that loads existing AI classifications."""

    file_path = Path(
        state.get("classification_file", str(CLASSIFICATION_FILE))
    )

    classifications = load_classifications(file_path)

    execution_id = state.get("execution_id")

    if execution_id:
        classifications = [
            item for item in classifications
            if item["execution_id"] == execution_id
        ]

    return {
        "classifications": classifications,
        "current_step": "classifications_loaded",
    }
