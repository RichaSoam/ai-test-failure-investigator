import argparse
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.analysis.analysis_runner import main as run_analysis
from src.classification.rule_based_classifier import classify_failure_with_rules
from scripts.classify_cucumber_failures import classify_batch
from src.ingestion.cucumber_parser import load_json
from src.investigation.investigation_graph import build_investigation_graph
from src.investigation.batch_investigator import investigate_batch


ROOT_DIR = Path(__file__).resolve().parents[1]


def generate_execution_metadata(report_path: Path, output_dir: Path) -> Path:
    """Generate execution metadata directly from the supplied report."""

    report = load_json(report_path)

    if not isinstance(report, list):
        raise ValueError(
            "Expected a legacy Ruby Cucumber JSON report containing a feature list."
        )

    total_scenarios = 0
    passed = 0
    failed = 0
    skipped = 0

    for feature in report:
        if not isinstance(feature, dict):
            continue

        for scenario in feature.get("elements", []):
            if not isinstance(scenario, dict):
                continue

            total_scenarios += 1

            statuses = [
                step.get("result", {}).get("status", "unknown")
                for step in scenario.get("steps", [])
            ]

            if "failed" in statuses:
                failed += 1
            elif statuses and all(status == "passed" for status in statuses):
                passed += 1
            elif "skipped" in statuses:
                skipped += 1

    if total_scenarios == 0:
        raise ValueError("The Cucumber report contains no scenarios.")

    if failed == 0:
        raise ValueError("The Cucumber report contains no failed scenarios.")

    execution_id = (
        "EXEC-"
        + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        + "-"
        + uuid.uuid4().hex[:6].upper()
    )

    metadata = {
        "execution_id": execution_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_report": report_path.name,
        "generated_by": "run_cucumber_investigation.py",
        "total_scenarios": total_scenarios,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "other": total_scenarios - passed - failed - skipped,
        "total_features": len(report),
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = output_dir / "execution_metadata.json"

    metadata_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    return metadata_path


def run_pipeline(args):
    report_path = args.report.resolve()

    if not report_path.exists():
        raise FileNotFoundError(f"Cucumber report not found: {report_path}")

    # Generate a unique execution ID and output directory.
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_id = f"{timestamp}-{uuid.uuid4().hex[:6].upper()}"
    output_dir = ROOT_DIR / "test_data" / "incoming" / "runs" / run_id

    output_dir.mkdir(parents=True, exist_ok=True)

    print("\n========== CUCUMBER INVESTIGATION ==========")
    print("Input report:", report_path)
    print("Output folder:", output_dir)

    # 1. Generate metadata.
    metadata_path = generate_execution_metadata(report_path, output_dir)
    metadata = load_json(metadata_path)

    execution_id = metadata["execution_id"]

    print("\nExecution ID:", execution_id)
    print("Scenarios:", metadata["total_scenarios"])
    print("Passed:", metadata["passed"])
    print("Failed:", metadata["failed"])

    # 2. Run core analysis.
    core_analysis_path = output_dir / "core_analysis.json"

    print("\n========== STEP 1: CORE ANALYSIS ==========")

    run_analysis(
        report_file=report_path,
        metadata_file=metadata_path,
        output_file=core_analysis_path,
    )

    # 3. Classify failures.
    classification_path = output_dir / "classification_results.json"
    classification_errors_path = output_dir / "classification_errors.json"

    provider = args.classification_provider or os.getenv(
        "CLASSIFICATION_LLM_PROVIDER", "ollama"
    )
    model = args.classification_model or os.getenv("CLASSIFICATION_LLM_MODEL")

    print("\n========== STEP 2: CLASSIFICATION ==========")
    print("Classification provider:", provider)

    classify_batch(
        report_file=report_path,
        metadata_file=metadata_path,
        output_file=classification_path,
        error_file=classification_errors_path,
        delay=args.classification_delay,
        provider=provider,
        model=model,
    )

    classifications = load_json(classification_path)
    classification_errors = load_json(classification_errors_path)

    print("Successfully classified:", len(classifications))
    print("Classification errors:", len(classification_errors))

    if not classifications:
        raise RuntimeError(
            "No failures were classified. Investigation cannot continue."
        )

    # 4. Run the existing investigation graph.
    print("\n========== STEP 3: INVESTIGATION GRAPH ==========")

    graph = build_investigation_graph()

    initial_state = {
        "application": args.application,
        "application_version": args.application_version,
        "current_step": "starting",
        "status": "started",
        "core_analysis_file": str(core_analysis_path),
        "classification_file": str(classification_path),
    }

    result = graph.invoke(initial_state)

    print("\nLangGraph execution status:", result["status"])
    print("Execution ID:", result["execution_id"])
    print("Failure groups:", len(result["failure_groups"]))
    print("Scenario comparisons:", len(result["scenario_comparisons"]))
    print("Classifications loaded:", len(result["classifications"]))

    # 5. Run batch investigation with a unique output file.
    investigation_path = output_dir / "investigation_results.json"

    print("\n========== STEP 4: BATCH INVESTIGATION ==========")

    batch_result = investigate_batch(
        execution_id=result["execution_id"],
        application=result["application"],
        application_version=result["application_version"],
        classifications=result["classifications"],
        application_knowledge=result["application_knowledge"],
        historical_feedback=result["historical_feedback"],
        output_file=investigation_path,
    )

    report = batch_result["report"]

    # 6. Final summary.
    print("\n========== FINAL PIPELINE SUMMARY ==========")
    print("Execution ID:", execution_id)
    print("Failures in input report:", metadata["failed"])
    print("Successfully classified:", len(classifications))
    print("Classification errors:", len(classification_errors))
    print("Investigations completed:", report["investigated_failures"])
    print("Insufficient evidence:", report["insufficient_evidence_count"])
    print("Investigation errors:", len(batch_result["errors"]))
    print("Output folder:", output_dir)
    print("============================================")

    if (
        len(classifications) != metadata["failed"]
        or classification_errors
        or batch_result["errors"]
        or report["investigated_failures"] != len(classifications)
    ):
        print("\nWARNING: Pipeline completed with partial results.")
    else:
        print("\nAll failures were classified and investigated successfully.")


def main():
    parser = argparse.ArgumentParser(
        description="Run the complete Cucumber failure investigation pipeline."
    )

    parser.add_argument(
        "--report",
        type=Path,
        required=True,
        help="Path to the Cucumber JSON report.",
    )

    parser.add_argument(
        "--application",
        default="app_a",
        help="Application identifier (default: app_a).",
    )

    parser.add_argument(
        "--application-version",
        default="2.1",
        help="Application version (default: 2.1).",
    )

    parser.add_argument(
        "--classification-provider",
        choices=["ollama", "groq"],
        default=None,
        help="Optional classification provider override.",
    )

    parser.add_argument(
        "--classification-model",
        default=None,
        help="Optional classification model override.",
    )

    parser.add_argument(
        "--classification-delay",
        type=float,
        default=0,
        help="Delay in seconds between classification requests.",
    )

    args = parser.parse_args()
    run_pipeline(args)


if __name__ == "__main__":
    main()
