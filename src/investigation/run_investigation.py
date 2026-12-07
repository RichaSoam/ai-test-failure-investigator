
import logging

from src.investigation.investigation_graph import build_investigation_graph
from src.investigation.batch_investigator import (
    investigate_single_scenario,
    investigate_batch,
)


logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def print_execution_summary(result):
    print("\n========== LANGGRAPH EXECUTION ==========")
    print("Execution ID:", result["execution_id"])
    print("Total scenarios:", result["execution_summary"]["total_scenarios"])
    print("Failure groups:", len(result["failure_groups"]))
    print("Scenario comparisons:", len(result["scenario_comparisons"]))
    print("Classifications:", len(result["classifications"]))
    print("Status:", result["status"])
    print("=========================================")


def run_single(result, scenario_id):
    single_result = investigate_single_scenario(
        execution_id=result["execution_id"],
        application=result["application"],
        application_version=result["application_version"],
        scenario_id=scenario_id,
        classifications=result["classifications"],
        application_knowledge=result["application_knowledge"],
        historical_feedback=result["historical_feedback"],
    )

    investigation = single_result["investigation"]

    print("\n========== SINGLE INVESTIGATION ==========")
    print("Scenario:", investigation["scenario_id"])
    print("Likely cause:", investigation["likely_cause"])
    print("Status:", investigation["investigation_status"])
    print("Confidence:", investigation["confidence"])
    print("Root cause confirmed:", investigation["root_cause_confirmed"])


def run_batch(result):
    batch_result = investigate_batch(
        execution_id=result["execution_id"],
        application=result["application"],
        application_version=result["application_version"],
        classifications=result["classifications"],
        application_knowledge=result["application_knowledge"],
        historical_feedback=result["historical_feedback"],
    )

    report = batch_result["report"]

    print("\n========== FINAL BATCH SUMMARY ==========")
    print("Total failures:", report["total_failures"])
    print("Investigated:", report["investigated_failures"])
    print("Insufficient evidence:", report["insufficient_evidence_count"])
    print("Investigation errors:", len(batch_result["errors"]))


def main():
    graph = build_investigation_graph()

    initial_state = {
        "application": "app_a",
        "application_version": "2.1",
        "current_step": "starting",
        "status": "started",
        "core_analysis_file": "test_data/incoming/fresh_core_analysis.json",
        "classification_file": "test_data/incoming/fresh_classification_results.json",
    }

    result = graph.invoke(initial_state)

    print_execution_summary(result)

    # Select "single" or "batch".
    RUN_MODE = "batch"

    if RUN_MODE == "single":
        run_single(result, "search;scn-038")

    elif RUN_MODE == "batch":
        run_batch(result)

    else:
        raise ValueError(f"Unsupported run mode: {RUN_MODE}")


if __name__ == "__main__":
    main()
