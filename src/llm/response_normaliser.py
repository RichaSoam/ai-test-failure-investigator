
import logging
from typing import Any


logger = logging.getLogger(__name__)


def _to_string_list(value: Any) -> list[str]:
    """Convert supported string/list formats into a consistent list."""

    if value is None:
        return []

    if isinstance(value, str):
        return [
            item.strip()
            for item in value.splitlines()
            if item.strip()
        ]

    if isinstance(value, list):
        return [
            str(item).strip()
            for item in value
            if item is not None and str(item).strip()
        ]

    return []


def normalise_investigation_response(
    response: dict[str, Any],
) -> dict[str, Any]:
    """
    Normalise supported LLM response variations.

    This function does not invent missing investigation evidence
    or mandatory scenario information.
    """

    if not isinstance(response, dict):
        raise ValueError(
            "The AI response must be a JSON object."
        )

    result = response.copy()

    # Normalise recommended actions
    result["recommended_action"] = _to_string_list(
        result.get("recommended_action")
    )

    # Normalise missing evidence
    result["missing_evidence"] = _to_string_list(
        result.get("missing_evidence")
    )
    
    # Normalise evidence
    evidence = result.get("evidence")

    if evidence is None:
        result["evidence"] = []

    elif isinstance(evidence, str):
        result["evidence"] = [
            {
                "source": "LLM response",
                "description": evidence,
                "evidence_type": "failure_report",
            }
        ]

    elif isinstance(evidence, list):
        valid_evidence = []

        for index, item in enumerate(evidence):
            # Discard empty objects, but do not invent evidence.
            if isinstance(item, dict) and not item:
                logger.warning(
                    "Discarding empty evidence item at index %s",
                    index,
                )
                continue

            # Preserve non-empty objects for strict Pydantic validation.
            valid_evidence.append(item)

        result["evidence"] = valid_evidence


    # Normalise alternative explanations
    alternatives = result.get("alternative_explanations")

    if alternatives is None:
        result["alternative_explanations"] = []
    elif isinstance(alternatives, str):
        result["alternative_explanations"] = [
            {"explanation": alternatives, "supporting_evidence": []}
        ]
    elif isinstance(alternatives, list):
        result["alternative_explanations"] = [
            (
                {"explanation": item, "supporting_evidence": []}
                if isinstance(item, str)
                else item
            )
            for item in alternatives
        ]

    return result
