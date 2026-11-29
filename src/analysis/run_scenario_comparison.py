
import json
from pathlib import Path

from src.ingestion.cucumber_parser import parse_cucumber_report
from src.analysis.scenario_comparator import compare_scenarios


ROOT = Path(__file__).resolve().parents[2]

REPORT_FILE = ROOT / "test_data" / "sample_cucumber.json"
METADATA_FILE = ROOT / "test_data" / "execution_metadata.json"
OUTPUT_FILE = ROOT / "test_data" / "scenario_comparisons.json"


def main():
    parsed_data = parse_cucumber_report(
        REPORT_FILE,
        METADATA_FILE
    )

    scenarios = parsed_data["scenarios"]

    # Generate comparisons
    comparisons = compare_scenarios(scenarios)

    # Calculate summary
    with_evidence = sum(
        1 for item in comparisons
        if item["total_related_passed"] > 0
    )

    without_evidence = sum(
        1 for item in comparisons
        if item["total_related_passed"] == 0
    )

    result = {
        "execution_id": parsed_data["execution_id"],
        "total_scenarios": len(scenarios),
        "total_passed": sum(
            1 for s in scenarios if s.get("status") == "passed"
        ),
        "total_failed": sum(
            1 for s in scenarios if s.get("status") == "failed"
        ),
        "total_comparisons": len(comparisons),
        "comparisons_with_passed_evidence": with_evidence,
        "comparisons_without_passed_evidence": without_evidence,
        "comparisons": comparisons,
    }

    # Save JSON report
    OUTPUT_FILE.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    # Print summary
    print("Total scenarios:", result["total_scenarios"])
    print("Passed:", result["total_passed"])
    print("Failed:", result["total_failed"])
    print("Failed scenarios compared:", result["total_comparisons"])

    print(
        "\nComparisons with passed evidence:",
        with_evidence
    )

    print(
        "Comparisons without passed evidence:",
        without_evidence
    )

    # Print individual comparisons
    for item in comparisons:
        print("\n" + "=" * 55)
        print("Failed scenario:", item["failed_scenario_id"])
        print("Scenario:", item["failed_scenario"])
        print("Feature:", item["feature"])

        print("Strong matches:", item["strong_match_count"])
        print(
            "Feature context:",
            item["feature_context_match_count"]
        )
        print(
            "Cross-feature matches:",
            item["cross_feature_match_count"]
        )

        for match in item["strong_matches"][:3]:
            print(
                "  STRONG:",
                match["scenario_id"],
                "|",
                match["scenario"],
                "| Similarity:",
                match["name_similarity"],
            )

        for match in item["cross_feature_matches"][:3]:
            print(
                "  CROSS-FEATURE:",
                match["scenario_id"],
                "|",
                match["scenario"],
                "| Similarity:",
                match["name_similarity"],
            )

    print("\nSaved results to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()