
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.classification.groq_classifier import classify_failure
from src.ingestion.cucumber_parser import parse_cucumber_report
from src.models.failure_models import FailureRecord


load_dotenv(ROOT / ".env")

REPORT_PATH = ROOT / "test_data" / "sample_cucumber.json"
METADATA_PATH = ROOT / "test_data" / "execution_metadata.json"

OUTPUT_PATH = ROOT / "test_data" / "classification_results.json"
ERROR_PATH = ROOT / "test_data" / "classification_errors.json"


def save_json(path, data):
    path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )


def main():
    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing.")

    if not model:
        raise ValueError("GROQ_MODEL is missing.")

    client = Groq(api_key=api_key)

    parsed = parse_cucumber_report(
        REPORT_PATH,
        METADATA_PATH,
    )

    failures = [
        FailureRecord.model_validate(item)
        for item in parsed["failures"]
    ]

    results_file = ROOT / "test_data" / "classification_results.json"
    errors_file = ROOT / "test_data" / "classification_errors.json"

    if results_file.exists():
        results = json.loads(results_file.read_text())
    else:
        results = []

    completed_ids = {
        item["scenario_id"] for item in results
}   

    print(f"Already classified: {len(completed_ids)}")
    errors = []

    print(f"Starting classification of {len(failures)} failures")

    for index, failure in enumerate(failures, start=1):
        scenario_id = failure.scenario_id

        if scenario_id in completed_ids:
            print(f"Skipping already classified: {scenario_id}")
            continue

        print(
            f"\n[{index}/{len(failures)}] "
            f"{failure.scenario}"
        )

        try:
            classification = classify_failure(
                failure,
                client=client,
                model=model,
            )

            result = {
                "execution_id": failure.execution_id,
                "scenario_id": failure.scenario_id,
                "feature": failure.feature,
                "scenario": failure.scenario,
                "line": failure.line,
                "classification": classification.model_dump(),
            }

            results.append(result)
            completed_ids.add(scenario_id)

            # Save after each successful API call.
            save_json(OUTPUT_PATH, results)

            print(
                f"Category: {classification.category} | "
                f"Confidence: {classification.confidence}"
            )

        except Exception as exc:
            error = {
                "scenario_id": failure.scenario_id,
                "scenario": failure.scenario,
                "error": str(exc),
            }

            errors.append(error)
            save_json(ERROR_PATH, errors)

            print(f"Classification failed: {exc}")

        # Avoid sending requests too rapidly.
        if index < len(failures):
            time.sleep(1)

    print("\n--- BATCH CLASSIFICATION SUMMARY ---")
    print(f"Total failures: {len(failures)}")
    print(f"Successfully classified: {len(results)}")
    print(f"Failed API/classification calls: {len(errors)}")
    print(f"Results saved to: {OUTPUT_PATH}")

    if errors:
        print(f"Errors saved to: {ERROR_PATH}")


if __name__ == "__main__":
    main()

