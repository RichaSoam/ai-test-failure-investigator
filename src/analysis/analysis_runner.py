
import json
import argparse
from pathlib import Path

from src.ingestion.cucumber_parser import parse_cucumber_report
from src.analysis.failure_grouper import group_failures
from src.analysis.scenario_comparator import compare_scenarios


ROOT = Path(__file__).resolve().parents[2]

REPORT_FILE = ROOT / "test_data" / "sample_cucumber.json"
METADATA_FILE = ROOT / "test_data" / "execution_metadata.json"
OUTPUT_FILE = ROOT / "test_data" / "core_analysis.json"


def main(
    report_file=REPORT_FILE,
    metadata_file=METADATA_FILE,
    output_file=OUTPUT_FILE,
):

    parsed_data = parse_cucumber_report(
        report_file,
        metadata_file
    )

    scenarios = parsed_data["scenarios"]
    failures = parsed_data["failures"]

    # 1. Group related failures
    failure_groups = group_failures(failures)

    # 2. Compare failed scenarios against passed scenarios
    scenario_comparisons = compare_scenarios(scenarios)

    # 3. Calculate grouping summary
    multi_scenario_groups = [
        group for group in failure_groups
        if group["scenario_count"] > 1
    ]

    # 4. Calculate comparison summary
    comparisons_with_strong_matches = sum(
        1 for item in scenario_comparisons
        if item["strong_match_count"] > 0
    )

    comparisons_with_context_only = sum(
        1 for item in scenario_comparisons
        if (
            item["strong_match_count"] == 0
            and item["feature_context_match_count"] > 0
        )
    )

    comparisons_with_cross_feature_matches = sum(
        1 for item in scenario_comparisons
        if item["cross_feature_match_count"] > 0
    )

    # 5. Build combined report
    result = {
        "execution_id": parsed_data["execution_id"],

        "execution_summary": parsed_data["summary"],

        "failure_grouping": {
            "total_failures": len(failures),
            "total_groups": len(failure_groups),
            "multi_scenario_groups": len(multi_scenario_groups),
            "single_failure_groups": (
                len(failure_groups) - len(multi_scenario_groups)
            ),
            "groups": failure_groups,
        },

        "passed_failed_comparison": {
            "total_failed_scenarios_compared": len(scenario_comparisons),

            "comparisons_with_strong_matches": (
                comparisons_with_strong_matches
            ),

            "comparisons_with_context_only": (
                comparisons_with_context_only
            ),

            "comparisons_with_cross_feature_matches": (
                comparisons_with_cross_feature_matches
            ),

            "comparisons": scenario_comparisons,
        },
    }

    output_file.parent.mkdir(parents=True, exist_ok=True)

    output_file.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    # 6. Print summary
    print("\n========== CORE ANALYSIS ==========")

    print("Execution ID:", result["execution_id"])
    print("Total scenarios:", parsed_data["summary"]["total_scenarios"])
    print("Passed:", parsed_data["summary"]["passed"])
    print("Failed:", parsed_data["summary"]["failed"])

    print("\n--- FAILURE GROUPING ---")
    print("Total groups:", len(failure_groups))
    print("Multi-scenario groups:", len(multi_scenario_groups))

    print("\n--- PASSED/FAILED COMPARISON ---")
    print("Failed scenarios compared:", len(scenario_comparisons))
    print("With strong matches:", comparisons_with_strong_matches)
    print("With context only:", comparisons_with_context_only)
    print(
        "With cross-feature matches:",
        comparisons_with_cross_feature_matches
    )

    print("\nSaved core analysis to:", output_file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run Cucumber failure grouping and scenario comparison."
    )

    parser.add_argument(
        "--report",
        type=Path,
        default=REPORT_FILE,
        help="Path to Cucumber JSON report",
    )

    parser.add_argument(
        "--metadata",
        type=Path,
        default=METADATA_FILE,
        help="Path to execution metadata JSON",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_FILE,
        help="Path for core analysis output JSON",
    )

    args = parser.parse_args()

    main(
        report_file=args.report,
        metadata_file=args.metadata,
        output_file=args.output,
    )
