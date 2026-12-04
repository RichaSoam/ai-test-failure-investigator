
import json
from pathlib import Path

from src.investigation.investigation_processor import (
    assign_investigation_status,
)
from src.models.investigation_models import ScenarioInvestigation


INPUT_FILE = Path("test_data/investigation_results.json")
OUTPUT_FILE = Path("test_data/investigation_results_re_evaluated.json")


def main():
    with INPUT_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    report = data.get("report", {})
    investigations = report.get("investigations", [])

    if not investigations:
        raise ValueError(
            "No investigation records found inside report.investigations"
        )

    counts = {
        "likely_cause_identified": 0,
        "insufficient_evidence": 0,
        "root_cause_confirmed": 0,
        "investigation_error": 0,
    }

    updated_investigations = []

    for record in investigations:
        investigation = ScenarioInvestigation.model_validate(record)

        updated = assign_investigation_status(investigation)
        result = updated.model_dump()

        status = result["investigation_status"]
        counts[status] += 1

        updated_investigations.append(result)

        print(f'{result["scenario_id"]}: {status}')

    report["investigations"] = updated_investigations
    report["investigated_failures"] = len(updated_investigations)

    report["likely_cause_identified_count"] = counts[
        "likely_cause_identified"
    ]
    report["insufficient_evidence_count"] = counts[
        "insufficient_evidence"
    ]
    report["root_cause_confirmed_count"] = counts[
        "root_cause_confirmed"
    ]

    data["report"] = report

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)

    print("\nRe-evaluation summary")
    print("---------------------")

    for status, count in counts.items():
        print(f"{status}: {count}")

    print(f"Total re-evaluated: {len(updated_investigations)}")
    print(f"Original errors preserved: {len(data.get('errors', []))}")
    print(f"\nUpdated file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
