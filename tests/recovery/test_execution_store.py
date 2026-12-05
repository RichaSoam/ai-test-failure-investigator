import pytest

from src.recovery.execution_models import (
    ExecutionMode,
    ExecutionStatus,
    RecoveryExecutionRecord,
)
from src.recovery.execution_store import (
    get_execution_by_id,
    get_executions_by_scenario,
    save_execution_record,
)


@pytest.fixture
def sample_record():
    return RecoveryExecutionRecord(
        execution_id="EXEC-STORE-001",
        scenario_id="SCN-STORE-001",
        approval_id="APR-STORE-001",
        recovery_action="investigate_locator",
        execution_mode=ExecutionMode.DRY_RUN,
        execution_status=ExecutionStatus.SIMULATED,
        message="Dry-run completed.",
    )


def test_save_and_retrieve_execution(sample_record, tmp_path):
    db_path = tmp_path / "test_executions.db"

    save_execution_record(sample_record, db_path)

    retrieved = get_execution_by_id(
        sample_record.execution_id,
        db_path,
    )

    assert retrieved is not None
    assert retrieved.execution_id == sample_record.execution_id
    assert retrieved.scenario_id == sample_record.scenario_id
    assert retrieved.execution_status == ExecutionStatus.SIMULATED


def test_retrieve_executions_by_scenario(sample_record, tmp_path):
    db_path = tmp_path / "test_executions.db"

    save_execution_record(sample_record, db_path)

    records = get_executions_by_scenario(
        sample_record.scenario_id,
        db_path,
    )

    assert len(records) == 1
    assert records[0].execution_id == sample_record.execution_id


def test_missing_execution_returns_none(tmp_path):
    db_path = tmp_path / "test_executions.db"

    result = get_execution_by_id(
        "UNKNOWN-EXECUTION",
        db_path,
    )

    assert result is None


def test_missing_scenario_returns_empty_list(tmp_path):
    db_path = tmp_path / "test_executions.db"

    result = get_executions_by_scenario(
        "UNKNOWN-SCENARIO",
        db_path,
    )

    assert result == []


def test_duplicate_execution_id_is_rejected(sample_record, tmp_path):
    db_path = tmp_path / "test_executions.db"

    save_execution_record(sample_record, db_path)

    with pytest.raises(ValueError, match="already exists"):
        save_execution_record(sample_record, db_path)


def test_blocked_execution_preserves_reasons(tmp_path):
    db_path = tmp_path / "test_executions.db"

    record = RecoveryExecutionRecord(
        execution_id="EXEC-STORE-002",
        scenario_id="SCN-STORE-002",
        approval_id="APR-STORE-002",
        recovery_action="retry_once",
        execution_mode="dry_run",
        execution_status="blocked",
        message="Execution blocked.",
        blocking_reasons=[
            "Retry safety not confirmed.",
            "Environment health not confirmed.",
        ],
    )

    save_execution_record(record, db_path)

    retrieved = get_execution_by_id(
        record.execution_id,
        db_path,
    )

    assert retrieved is not None
    assert retrieved.execution_status == ExecutionStatus.BLOCKED
    assert retrieved.blocking_reasons == record.blocking_reasons


def test_multiple_executions_for_same_scenario(sample_record, tmp_path):
    db_path = tmp_path / "test_executions.db"

    # Save the first execution
    save_execution_record(sample_record, db_path)

    # Create a second execution for the same scenario
    second_record = sample_record.model_copy(
        update={
            "execution_id": "EXEC-STORE-003",
            "approval_id": "APR-STORE-002",
            "message": "Second dry-run completed.",
        }
    )

    save_execution_record(second_record, db_path)

    records = get_executions_by_scenario(
        sample_record.scenario_id,
        db_path,
    )

    assert len(records) == 2

    execution_ids = {record.execution_id for record in records}

    assert execution_ids == {
        "EXEC-STORE-001",
        "EXEC-STORE-003",
    }