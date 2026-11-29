
from typing import Any
import re


def normalise_text(value: str) -> set[str]:
    """
    Convert text into lowercase words for comparison.
    """

    if not value:
        return set()

    words = re.findall(r"[a-zA-Z0-9]+", value.lower())

    stop_words = {
        "the", "a", "an", "with", "for", "to",
        "and", "in", "on", "of", "is", "when"
    }

    return {
        word for word in words
        if word not in stop_words
    }


def calculate_similarity(text_a: str, text_b: str) -> float:
    """
    Calculate Jaccard similarity between two text values.
    """

    words_a = normalise_text(text_a)
    words_b = normalise_text(text_b)

    if not words_a or not words_b:
        return 0.0

    intersection = words_a.intersection(words_b)
    union = words_a.union(words_b)

    return round(len(intersection) / len(union), 3)


def compare_scenarios(
    scenarios: list[dict[str, Any]],
    similarity_threshold: float = 0.3,
) -> list[dict[str, Any]]:
    """
    Compare failed scenarios against passed scenarios.

    Results are separated into:
    - Strong matches
    - Same-feature context matches
    - Cross-feature matches

    These are evidence categories, not confirmed root causes.
    """

    passed_scenarios = [
        scenario for scenario in scenarios
        if scenario.get("status") == "passed"
    ]

    failed_scenarios = [
        scenario for scenario in scenarios
        if scenario.get("status") == "failed"
    ]

    comparisons = []

    for failed in failed_scenarios:

        strong_matches = []
        feature_context_matches = []
        cross_feature_matches = []

        failed_name = failed.get("scenario", "")
        failed_feature = failed.get("feature", "")

        for passed in passed_scenarios:

            passed_name = passed.get("scenario", "")
            passed_feature = passed.get("feature", "")

            same_feature = (
                failed_feature.lower() == passed_feature.lower()
                if failed_feature and passed_feature
                else False
            )

            name_similarity = calculate_similarity(
                failed_name,
                passed_name
            )

            match = {
                "scenario_id": passed.get("scenario_id"),
                "scenario": passed_name,
                "feature": passed_feature,
                "same_feature": same_feature,
                "name_similarity": name_similarity,
                "status": "passed",
            }

            if same_feature and name_similarity >= similarity_threshold:
                strong_matches.append(match)

            elif same_feature:
                feature_context_matches.append(match)

            elif name_similarity >= similarity_threshold:
                cross_feature_matches.append(match)

        # Rank strongest evidence first within each category.
        strong_matches.sort(
            key=lambda item: item["name_similarity"],
            reverse=True,
        )

        feature_context_matches.sort(
            key=lambda item: item["name_similarity"],
            reverse=True,
        )

        cross_feature_matches.sort(
            key=lambda item: item["name_similarity"],
            reverse=True,
        )

        total_related = (
            len(strong_matches)
            + len(feature_context_matches)
            + len(cross_feature_matches)
        )

        comparisons.append({
            "failed_scenario_id": failed.get("scenario_id"),
            "failed_scenario": failed_name,
            "feature": failed_feature,

            "strong_matches": strong_matches,
            "strong_match_count": len(strong_matches),

            "feature_context_matches": feature_context_matches,
            "feature_context_match_count": len(feature_context_matches),

            "cross_feature_matches": cross_feature_matches,
            "cross_feature_match_count": len(cross_feature_matches),

            "total_related_passed": total_related,

            "comparison_status": (
                "supporting_passed_evidence_found"
                if total_related > 0
                else "no_related_passed_evidence_found"
            ),
        })

    return comparisons
