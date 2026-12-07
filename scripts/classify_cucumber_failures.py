
from dotenv import load_dotenv
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

import argparse
import os
import json
import time
from pathlib import Path

from src.classification.ollama_classifier import (
    classify_failure as classify_with_ollama,
)

from src.classification.groq_classifier import (
    classify_failure as classify_with_groq,
)
from src.classification.rule_based_classifier import classify_failure_with_rules
from src.ingestion.cucumber_parser import parse_cucumber_report
from src.models.failure_models import FailureRecord


ROOT_DIR = Path(__file__).resolve().parents[1]

def classify_with_provider(failure, provider, model=None):
    """Classify a failure using the selected LLM provider."""

    provider = provider.lower()

    if provider == "ollama":
        return classify_with_ollama(
            failure,
            model=model or "qwen2.5:3b",
        )

    if provider == "groq":
        return classify_with_groq(
            failure,
            model=model,
        )

    raise ValueError(
        f"Unsupported classification provider: {provider}"
    )


def save_json(data, file_path):
    """Save JSON atomically to avoid losing partial results."""

    file_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_file = file_path.with_suffix(
        file_path.suffix + ".tmp"
    )

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    temporary_file.replace(file_path)


def load_existing_records(file_path, execution_id, record_type):
    """Load saved classification results or errors for the same execution."""

    if not file_path.exists():
        return []

    with file_path.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError(
            f"{record_type} file must contain a JSON list: {file_path}"
        )

    seen_ids = set()

    for record in records:
        if not isinstance(record, dict):
            raise ValueError(
                f"Invalid record in {record_type} file: {file_path}"
            )

        if record.get("execution_id") != execution_id:
            raise ValueError(
                f"Execution ID mismatch in {record_type} file. "
                f"Expected {execution_id}, found "
                f"{record.get('execution_id')}."
            )

        scenario_id = record.get("scenario_id")

        if not scenario_id:
            raise ValueError(
                f"Missing scenario_id in {record_type} file."
            )

        if scenario_id in seen_ids:
            raise ValueError(
                f"Duplicate scenario_id in {record_type} file: "
                f"{scenario_id}"
            )

        seen_ids.add(scenario_id)

    return records

def classify_batch(
    report_file,
    metadata_file,
    output_file,
    error_file,
    delay=0,
    limit=None,
    provider="ollama",
    model=None,
):
    parsed_data = parse_cucumber_report(
        report_file,
        metadata_file,
    )

    execution_id = parsed_data["execution_id"]

    failures = [
        FailureRecord.model_validate(record)
        for record in parsed_data["failures"]
    ]
    if limit is not None:
        failures = failures[:limit]


    results = load_existing_records(
        output_file,
        execution_id,
        "classification results",
    )

    errors = load_existing_records(
        error_file,
        execution_id,
        "classification errors",
    )

    completed_ids = {
        record["scenario_id"]
        for record in results
    }

    print(f"Already classified: {len(completed_ids)}")
    print(f"Previously failed : {len(errors)}")

    rule_count = 0
    ollama_count = 0
    skipped_count = 0
    groq_count = 0


    print(f"\nExecution ID: {execution_id}")
    print(f"Total failures: {len(failures)}")
    print("\nStarting classification...\n")


    for index, failure in enumerate(failures, start=1):

        scenario_id = failure.scenario_id

        # Skip scenarios that were already classified successfully.
        if scenario_id in completed_ids:
            skipped_count += 1
            print(
                f"[{index}/{len(failures)}] "
                f"{scenario_id} - skipped (already classified)"
            )
            continue

        outcome = "error"

        try:
            classification = classify_failure_with_rules(failure)

            if classification is not None:
                classification_source = "rule_based"
                actual_provider = "rule_based"
                actual_model = None

            else:
                classification = classify_with_provider(
                    failure,
                    provider=provider,
                    model=model,
                )

                classification_source = provider
                actual_provider = provider

                if provider == "ollama":
                    actual_model = model or "qwen2.5:3b"
                elif provider == "groq":
                    actual_model = model or os.getenv("GROQ_MODEL")

            record = {
                "execution_id": failure.execution_id,
                "scenario_id": scenario_id,
                "feature": failure.feature,
                "scenario": failure.scenario,
                "line": failure.line,
                "classification": classification.model_dump(),
                "classification_source": classification_source,
                "provider": actual_provider,
                "model": actual_model,
            }

            results.append(record)
            completed_ids.add(scenario_id)

            errors = [
                item for item in errors
                if item["scenario_id"] != scenario_id
            ]

            if classification_source == "rule_based":
                rule_count += 1
            elif classification_source == "ollama":
                ollama_count += 1
            elif classification_source == "groq":
                groq_count += 1

            outcome = "classified"


        except Exception as exc:

            # Keep only the latest error for this scenario.
            errors = [
                item for item in errors
                if item["scenario_id"] != scenario_id
            ]

            errors.append({
                "execution_id": failure.execution_id,
                "scenario_id": scenario_id,
                "feature": failure.feature,
                "scenario": failure.scenario,
                "error": str(exc),
            })

        # Persist progress after every attempted scenario.
        save_json(results, output_file)
        save_json(errors, error_file)

        print(
            f"[{index}/{len(failures)}] "
            f"{scenario_id} - {outcome}"
        )

        if delay > 0 and index < len(failures):
            time.sleep(delay)


    print("\n========== BATCH CLASSIFICATION SUMMARY ==========")
    print(f"Total failures       : {len(failures)}")
    print(f"Successful results   : {len(results)}")
    print(f"Rule-based           : {rule_count}")
    print(f"Ollama               : {ollama_count}")
    print(f"Groq                 : {groq_count}")
    print(f"Skipped (completed)  : {skipped_count}")
    print(f"Classification errors: {len(errors)}")
    print(f"\nResults saved to: {output_file}")
    print(f"Errors saved to : {error_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Classify failures from a Cucumber JSON report."
    )

    parser.add_argument(
        "--report",
        default="test_data/incoming/fresh_cucumber_report.json",
    )

    parser.add_argument(
        "--metadata",
        default="test_data/incoming/fresh_execution_metadata.json",
    )

    parser.add_argument(
        "--output",
        default="test_data/incoming/fresh_classification_results.json",
    )

    parser.add_argument(
        "--errors",
        default="test_data/incoming/fresh_classification_errors.json",
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=0,
        help="Optional delay in seconds between classifications.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of failures to classify.",
    )
    parser.add_argument(
    "--provider",
    choices=["ollama", "groq"],
    default=os.getenv("CLASSIFICATION_LLM_PROVIDER", "ollama"),
    help="LLM provider for failure classification.",
    )

    parser.add_argument(
    "--model",
    default=os.getenv("CLASSIFICATION_LLM_MODEL"),
    help="Optional model override for the selected provider.",
    )

    args = parser.parse_args()

    classify_batch(
        report_file=ROOT_DIR / args.report,
        metadata_file=ROOT_DIR / args.metadata,
        output_file=ROOT_DIR / args.output,
        error_file=ROOT_DIR / args.errors,
        delay=args.delay,
        limit=args.limit,
        provider=args.provider,
        model=args.model
    )


if __name__ == "__main__":
    main()