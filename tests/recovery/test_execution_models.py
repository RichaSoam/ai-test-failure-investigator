
import pytest
from pydantic import ValidationError

from src.recovery.execution_models import (
    ExecutionMode,
    ExecutionStatus,
    RecoveryExecutionRecord,
)
from src.recovery.recovery_models import RecoveryAction


def test_execution_record_defaults_to_dry_run():
    record = RecoveryExecutionRecord(
        execution_id="EXEC-TEST-001",
        scenario_id="SCN-001",
        approval_id="APR-001",
        recovery_action=RecoveryAction.INVESTIGATE_LOCATOR,
    )

    assert record.execution_mode == ExecutionMode.DRY_RUN
    assert record.execution_status == ExecutionStatus.PENDING
    assert record.attempt_number == 1
    assert record.max_attempts == 1


def test_execution_record_rejects_more_than_one_attempt():
    with pytest.raises(ValidationError):
        RecoveryExecutionRecord(
            execution_id="EXEC-TEST-002",
            scenario_id="SCN-002",
            approval_id="APR-002",
            recovery_action=RecoveryAction.RETRY_ONCE,
            max_attempts=2,
        )


def test_execution_record_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        RecoveryExecutionRecord(
            execution_id="EXEC-TEST-003",
            scenario_id="SCN-003",
            approval_id="APR-003",
            recovery_action=RecoveryAction.RETRY_ONCE,
            unexpected_field="not allowed",
        )
