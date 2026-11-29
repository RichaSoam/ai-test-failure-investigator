
import json
from pathlib import Path

from src.ingestion.cucumber_parser import parse_cucumber_report
from src.analysis.failure_grouper import group_failures


ROOT = Path(__file__).resolve().parents[2]

REPORT_FILE = ROOT / "test_data" / "sample_cucumber.json"
METADATA_FILE = ROOT / "test_data" / "execution_metadata.json"
OUTPUT_FILE = ROOT / "test_data" / "failure_groups.json"


def main():
    parsed_data = parse_cucumber_report(
        REPORT_FILE,
        METADATA_FILE
    )

    failures = parsed_data["failures"]

    groups = group_failures(failures)

    result = {
        "execution_id": parsed_data["execution_id"],
        "total_failures": len(failures),
        "total_groups": len(groups),
        "groups": groups,
    }

    OUTPUT_FILE.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    print(f"Total failures: {len(failures)}")
    print(f"Total groups: {len(groups)}")

    for group in groups:
        print("\n" + "=" * 50)
        print(f"Group: {group['group_id']}")
        print(f"Exception: {group['exception_type']}")
        print(f"Source: {group['source_method']}")
        print(f"Scenarios: {group['scenario_count']}")
        print(f"Scenario IDs: {group['scenario_ids']}")
        print(f"Relationship: {group['relationship']}")

    print(f"\nSaved grouping results to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
