
import json

import pytest

from src.investigation.classification_loader import (
    load_classifications,
    load_classifications_node,
)


def test_load_classifications():
    results = load_classifications()

    assert len(results) == 20
    assert results[0]["execution_id"] == "EXEC-001"
    assert results[0]["scenario_id"] == "login;scn-003"
    assert results[0]["classification"]["category"] in {
        "synchronization",
        "api_backend",
        "locator",
        "environment",
        "test_data",
        "application_defect",
        "unknown",
    }


def test_load_classifications_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_classifications(tmp_path / "missing.json")


def test_load_classifications_invalid_format(tmp_path):
    file_path = tmp_path / "invalid.json"
    file_path.write_text(
        json.dumps({"scenario_id": "login;scn-003"}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="JSON list"):
        load_classifications(file_path)


def test_load_classifications_node():
    state = {"execution_id": "EXEC-001"}

    result = load_classifications_node(state)

    assert len(result["classifications"]) == 20
    assert result["current_step"] == "classifications_loaded"


def test_classifications_are_filtered_by_execution():
    state = {"execution_id": "EXEC-UNKNOWN"}

    result = load_classifications_node(state)

    assert result["classifications"] == []
