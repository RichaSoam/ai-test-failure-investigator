
import json

import pytest

from src.investigation.execution_loader import (
    load_execution_analysis,
    load_execution_node,
)


def test_load_execution_analysis():
    data = load_execution_analysis()

    assert data["execution_id"] == "EXEC-001"
    assert data["execution_summary"]["total_scenarios"] == 100
    assert data["failure_grouping"]["total_groups"] == 10
    assert len(data["passed_failed_comparison"]["comparisons"]) == 20


def test_load_execution_analysis_file_not_found(tmp_path):
    missing_file = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):
        load_execution_analysis(missing_file)


def test_load_execution_analysis_missing_keys(tmp_path):
    invalid_file = tmp_path / "invalid.json"
    invalid_file.write_text(
        json.dumps({"execution_id": "EXEC-001"}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing required keys"):
        load_execution_analysis(invalid_file)


def test_load_execution_node():
    state = {}

    result = load_execution_node(state)

    assert result["execution_id"] == "EXEC-001"
    assert len(result["failure_groups"]) == 10
    assert len(result["scenario_comparisons"]) == 20
    assert result["current_step"] == "execution_analysis_loaded"
    assert result["status"] == "in_progress"
