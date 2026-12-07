
import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path


def generate_metadata(
    report_path,
    project="Synthetic QA Automation Project",
    framework="Ruby Cucumber + Watir",
    environment="QA",
    branch="main",
    build_number="",
):
    report_path = Path(report_path)

    if not report_path.exists():
        raise FileNotFoundError(f"Report not found: {report_path}")

    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid Cucumber JSON: {exc}") from exc

    if not isinstance(report, list):
        raise ValueError("Expected Cucumber JSON to contain a list of features.")

    passed = 0
    failed = 0
    skipped = 0
    other = 0
    total = 0

    for feature in report:
        if not isinstance(feature, dict):
            continue

        for scenario in feature.get("elements", []):
            if not isinstance(scenario, dict):
                continue

            total += 1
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
            else:
                other += 1

    timestamp = datetime.now(timezone.utc)

    execution_id = (
        "EXEC-" + timestamp.strftime("%Y%m%d-%H%M%S")
        + "-" + uuid.uuid4().hex[:6].upper()
    )

    return {
        "execution_id": execution_id,
        "project": project,
        "framework": framework,
        "environment": environment,
        "branch": branch,
        "build_number": build_number or execution_id,
        "started_at": timestamp.isoformat(),
        "total_scenarios": total,
        "passed_scenarios": passed,
        "failed_scenarios": failed,
        "skipped_scenarios": skipped,
        "other_scenarios": other,
        "total_features": len(report),
        "data_type": "synthetic",
    }


def main():
    parser = argparse.ArgumentParser(
        description="Generate execution metadata from a Cucumber JSON report."
    )
    parser.add_argument("--report", required=True, help="Cucumber JSON report path")
    parser.add_argument(
        "--output",
        help="Metadata output path (defaults beside the report)"
    )
    parser.add_argument("--project", default="Synthetic QA Automation Project")
    parser.add_argument("--framework", default="Ruby Cucumber + Watir")
    parser.add_argument("--environment", default="QA")
    parser.add_argument("--branch", default="main")
    parser.add_argument("--build-number", default="")

    args = parser.parse_args()

    metadata = generate_metadata(
        report_path=args.report,
        project=args.project,
        framework=args.framework,
        environment=args.environment,
        branch=args.branch,
        build_number=args.build_number,
    )

    output_path = Path(
        args.output or Path(args.report).with_name("execution_metadata.json")
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"Metadata generated: {output_path}")
    print(f"Execution ID: {metadata['execution_id']}")
    print(f"Features: {metadata['total_features']}")
    print(f"Scenarios: {metadata['total_scenarios']}")
    print(
        f"Passed: {metadata['passed_scenarios']} | "
        f"Failed: {metadata['failed_scenarios']} | "
        f"Skipped: {metadata['skipped_scenarios']} | "
        f"Other: {metadata['other_scenarios']}"
    )


if __name__ == "__main__":
    main()
