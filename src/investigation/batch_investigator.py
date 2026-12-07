
import json
import os
import time
from pathlib import Path
from typing import Any

from src.investigation.investigation_processor import investigate_scenario
from src.models.investigation_models import InvestigationReport


ROOT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_FILE = ROOT_DIR / "test_data" / "investigation_results.json"
SINGLE_OUTPUT_FILE = (
    ROOT_DIR / "test_data" / "single_investigation_result.json"
)

# Configurable through .env
BATCH_DELAY_SECONDS = float(os.getenv("BATCH_DELAY_SECONDS", "2"))
MAX_RETRIES = int(os.getenv("BATCH_MAX_RETRIES", "2"))
RETRY_BASE_DELAY_SECONDS = float(
    os.getenv("BATCH_RETRY_BASE_DELAY_SECONDS", "5")
)


def is_transient_error(exc: Exception) -> bool:
    """Return True only for errors that may succeed on a later attempt."""
    error_text = f"{type(exc).__name__} {exc}".lower()

    transient_indicators = [
        "timeout",
        "timed out",
        "connection",
        "ratelimit",
        "rate limit",
        "429",
        "503",
        "service unavailable",
        "temporarily unavailable",
        "resource exhausted",
    ]

    return any(indicator in error_text for indicator in transient_indicators)


def get_friendly_error(exc: Exception) -> str:
    """Convert technical errors into understandable messages."""
    error_text = f"{type(exc).__name__} {exc}".lower()

    if any(
        item in error_text
        for item in [
            "ratelimit",
            "rate limit",
            "429",
            "resource exhausted",
        ]
    ):
        return "The AI service rate limit was reached. This scenario can be retried later."

    if any(
        item in error_text
        for item in [
            "timeout",
            "timed out",
            "connection",
            "503",
            "service unavailable",
        ]
    ):
        return "The AI service is temporarily unavailable. Please retry this scenario later."

    if any(
        item in error_text
        for item in [
            "validationerror",
            "schema",
            "invalid json",
            "jsondecodeerror",
            "tool call validation",
        ]
    ):
        return "The AI response could not be processed in the expected format."

    if "api key" in error_text or "authentication" in error_text:
        return "AI service configuration or authentication needs attention."

    return "This scenario could not be investigated. Please review the technical error."


def load_checkpoint(output_file: Path = OUTPUT_FILE) -> tuple[list[dict], list[dict]]:
    """
    Load previous results for the same execution.
    Successful investigations are retained; failed attempts can be retried.
    """
    if not output_file.exists():
        return [], []

    try:
        data = json.loads(output_file.read_text(encoding="utf-8"))
        report = data.get("report", {})

        investigations = report.get("investigations", [])
        errors = data.get("errors", [])

        return investigations, errors

    except (json.JSONDecodeError, OSError) as exc:
        raise ValueError(
            f"Could not read the existing investigation checkpoint: {exc}"
        ) from exc


def save_investigation_results(
    execution_id: str,
    application: str,
    application_version: str,
    total_failures: int,
    investigations: list[dict],
    errors: list[dict],
    output_file: Path = OUTPUT_FILE,
) -> None:
    """Save progress atomically after each scenario."""
    insufficient_count = sum(
        1
        for item in investigations
        if item.get("investigation_status") == "insufficient_evidence"
    )

    report = InvestigationReport(
        execution_id=execution_id,
        application=application,
        application_version=application_version,
        total_failures=total_failures,
        investigated_failures=len(investigations),
        insufficient_evidence_count=insufficient_count,
        investigations=investigations,
    )

    output = {
        "report": report.model_dump(),
        "errors": errors,
    }

    output_file.parent.mkdir(parents=True, exist_ok=True)

    temporary_file = output_file.with_suffix(".tmp")
    temporary_file.write_text(
        json.dumps(output, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    temporary_file.replace(output_file)


def investigate_batch(
    execution_id: str,
    application: str,
    application_version: str,
    classifications: list[dict],
    application_knowledge: list[dict],
    historical_feedback: list[dict],
    output_file: Path = OUTPUT_FILE,
) -> dict[str, Any]:

    if BATCH_DELAY_SECONDS < 0:
        raise ValueError("BATCH_DELAY_SECONDS cannot be negative.")

    if MAX_RETRIES < 0:
        raise ValueError("BATCH_MAX_RETRIES cannot be negative.")

    if RETRY_BASE_DELAY_SECONDS < 0:
        raise ValueError("BATCH_RETRY_BASE_DELAY_SECONDS cannot be negative.")

    print(f"\nStarting batch investigation: {len(classifications)} failures")
    print(f"Delay between scenarios: {BATCH_DELAY_SECONDS} seconds")
    print(f"Maximum retries per scenario: {MAX_RETRIES}")

    # Resume only when the existing checkpoint belongs to this execution.
    previous_investigations, previous_errors = load_checkpoint(output_file)

    if previous_investigations:
        previous_report = json.loads(
            output_file.read_text(encoding="utf-8")
        ).get("report", {})

        same_execution = (
            previous_report.get("execution_id") == execution_id
            and previous_report.get("application") == application
            and previous_report.get("application_version") == application_version
        )

        if same_execution:
            investigations = previous_investigations
            errors = previous_errors
            print("Existing checkpoint found. Resuming investigation.")
        else:
            investigations = []
            errors = []
            print("Different execution found. Starting a fresh investigation.")
    else:
        investigations = []
        errors = []

    # Only successful investigations are skipped.
    completed_ids = {
        item.get("scenario_id")
        for item in investigations
        if item.get("scenario_id")
    }

    pending_classifications = [
        item
        for item in classifications
        if item.get("scenario_id") not in completed_ids
    ]

    print(f"Already completed: {len(completed_ids)}")
    print(f"Remaining to investigate: {len(pending_classifications)}")

    for index, classification_record in enumerate(
        pending_classifications, start=1
    ):
        scenario_id = classification_record.get(
            "scenario_id", "unknown_scenario"
        )

        print(
            f"\n[{index}/{len(pending_classifications)}] "
            f"Investigating: {scenario_id}"
        )

        matching_knowledge = next(
            (
                item
                for item in application_knowledge
                if item.get("scenario_id") == scenario_id
            ),
            {},
        )

        investigation_result = None
        last_error = None

        for attempt in range(MAX_RETRIES + 1):
            try:
                investigation_result = investigate_scenario(
                    classification_record=classification_record,
                    application=application,
                    application_version=application_version,
                    knowledge_records=matching_knowledge.get("documents", []),
                    historical_feedback=historical_feedback,
                )

                break

            except Exception as exc:
                last_error = exc

                if attempt < MAX_RETRIES and is_transient_error(exc):
                    retry_delay = RETRY_BASE_DELAY_SECONDS * (2 ** attempt)

                    print(
                        f"Temporary service error for {scenario_id}. "
                        f"Retrying in {retry_delay} seconds "
                        f"(retry {attempt + 1}/{MAX_RETRIES})."
                    )

                    time.sleep(retry_delay)
                    continue

                break

        if investigation_result is not None:
            investigations.append(investigation_result)

            # Remove an older error if this scenario succeeds on resume.
            errors = [
                item for item in errors
                if item.get("scenario_id") != scenario_id
            ]

            print(
                f"Completed: {scenario_id} | "
                f"Status: {investigation_result.get('investigation_status')} | "
                f"Root cause confirmed: "
                f"{investigation_result.get('root_cause_confirmed', False)}"
            )

        else:
            error_record = {
                "scenario_id": scenario_id,
                "friendly_message": get_friendly_error(last_error),
                "technical_error": str(last_error),
            }

            # Keep only the latest error for this scenario.
            errors = [
                item for item in errors
                if item.get("scenario_id") != scenario_id
            ]
            errors.append(error_record)

            print(f"Could not investigate: {scenario_id}")
            print(f"Reason: {error_record['friendly_message']}")

        # Persist progress whether the scenario succeeded or failed.
        save_investigation_results(
            execution_id=execution_id,
            application=application,
            application_version=application_version,
            total_failures=len(classifications),
            investigations=investigations,
            errors=errors,
            output_file=output_file,
        )

        # Pace requests between scenarios, not after the final one.
        if (
            index < len(pending_classifications)
            and BATCH_DELAY_SECONDS > 0
        ):
            time.sleep(BATCH_DELAY_SECONDS)

    insufficient_count = sum(
        1
        for item in investigations
        if item.get("investigation_status") == "insufficient_evidence"
    )

    print("\n===== BATCH INVESTIGATION SUMMARY =====")
    print(f"Execution: {execution_id}")
    print(f"Total failures: {len(classifications)}")
    print(f"Successfully investigated: {len(investigations)}")
    print(f"Insufficient evidence: {insufficient_count}")
    print(f"Investigation errors: {len(errors)}")
    print(f"Saved report: {output_file}")

    return {
        "report": {
            "execution_id": execution_id,
            "application": application,
            "application_version": application_version,
            "total_failures": len(classifications),
            "investigated_failures": len(investigations),
            "insufficient_evidence_count": insufficient_count,
            "investigations": investigations,
        },
        "errors": errors,
    }

def investigate_single_scenario(
    execution_id: str,
    application: str,
    application_version: str,
    scenario_id: str,
    classifications: list[dict],
    application_knowledge: list[dict],
    historical_feedback: list[dict],
) -> dict[str, Any]:

    classification_record = next(
        (
            item
            for item in classifications
            if item.get("scenario_id") == scenario_id
        ),
        None,
    )

    if classification_record is None:
        raise ValueError(
            f"Scenario not found in classifications: {scenario_id}"
        )

    matching_knowledge = next(
        (
            item
            for item in application_knowledge
            if item.get("scenario_id") == scenario_id
        ),
        {},
    )

    print(f"Investigating single scenario: {scenario_id}")

    result = investigate_scenario(
        classification_record=classification_record,
        application=application,
        application_version=application_version,
        knowledge_records=matching_knowledge.get("documents", []),
        historical_feedback=historical_feedback,
    )

    output = {
        "execution_id": execution_id,
        "application": application,
        "application_version": application_version,
        "scenario_id": scenario_id,
        "investigation": result,
    }

    SINGLE_OUTPUT_FILE.write_text(
        json.dumps(output, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Investigation saved to: {SINGLE_OUTPUT_FILE}")
    print(f"Status: {result.get('investigation_status')}")
    print(f"Knowledge assessments: {len(result.get('knowledge_assessment', []))}")

    return output
