
import re
from collections import defaultdict
from typing import Any


def extract_error_signature(error_message: str) -> dict[str, str]:
    """
    Extract stable error details from a Cucumber failure message.
    """

    message = error_message or ""

    exception_match = re.search(
        r"([A-Za-z_:]+(?:Exception|Error))",
        message
    )

    exception_type = (
        exception_match.group(1)
        if exception_match
        else "UnknownError"
    )

    # Capture the first meaningful error line.
    lines = [
        line.strip()
        for line in message.splitlines()
        if line.strip()
    ]

    error_summary = ""

    for line in lines:
        if "Exception:" in line or "Error:" in line:
            error_summary = line
            break

    if not error_summary and lines:
        error_summary = lines[0]

    # Extract helper/source method from stack trace where available.
    source_match = re.search(
        r"/([^/\s]+\.rb):(\d+):in [`']([^`']+)",
        message
    )

    source_method = (
        f"{source_match.group(1)}:{source_match.group(3)}"
        if source_match
        else "UnknownSource"
    )

    return {
        "exception_type": exception_type,
        "error_summary": error_summary,
        "source_method": source_method,
    }


def group_failures(failures: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Group failures using their exception type and source method.

    Groups indicate possible relationships, not confirmed root causes.
    """

    grouped = defaultdict(list)

    for failure in failures:
        failed_steps = failure.get("failed_steps", [])

        if not failed_steps:
            signature = {
                "exception_type": "UnknownError",
                "error_summary": "No failed-step details available",
                "source_method": "UnknownSource",
            }
        else:
            # Use the first failed step for the initial grouping.
            error_message = failed_steps[0].get("error_message", "")
            signature = extract_error_signature(error_message)

        group_key = (
            signature["exception_type"],
            signature["source_method"],
        )

        grouped[group_key].append({
            "scenario_id": failure.get("scenario_id"),
            "feature": failure.get("feature"),
            "scenario": failure.get("scenario"),
            "uri": failure.get("uri"),
            "line": failure.get("line"),
            "error_summary": signature["error_summary"],
        })

    results = []

    for index, (group_key, scenarios) in enumerate(
        grouped.items(),
        start=1
    ):
        exception_type, source_method = group_key

        results.append({
            "group_id": f"FG-{index:03d}",
            "exception_type": exception_type,
            "source_method": source_method,
            "scenario_count": len(scenarios),
            "scenario_ids": [
                scenario["scenario_id"]
                for scenario in scenarios
            ],
            "scenarios": scenarios,
            "relationship": (
                "potentially_related"
                if len(scenarios) > 1
                else "single_failure"
            ),
            "root_cause_confirmed": False,
        })

    return results

