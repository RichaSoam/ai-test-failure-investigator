import re

from src.models.classification_models import FailureClassification


RULES = [
    {
        "pattern": re.compile(
            r"test user .* is locked due to exceeding max login attempts",
            re.IGNORECASE,
        ),
        "category": "test_data",
        "confidence": 0.99,
        "likely_cause": "Test account is locked after exceeding maximum login attempts.",
        "reasoning": "The failure explicitly identifies a locked test account.",
        "recommended_investigation": (
            "Verify the test account status and check whether a previous "
            "execution exhausted its login attempts. Reset or replace the "
            "account if appropriate."
        ),
    },
    {
        "pattern": re.compile(
            r"invalid selector|invalid xpath|SyntaxError: Failed to execute 'evaluate'",
            re.IGNORECASE,
        ),
        "category": "locator",
        "confidence": 0.99,
        "likely_cause": "The test uses an invalid element selector.",
        "reasoning": "The error explicitly identifies invalid selector syntax.",
        "recommended_investigation": (
            "Inspect the XPath or CSS selector in the page object and "
            "correct its syntax."
        ),
    },
    {
        "pattern": re.compile(
            r"StaleElementReferenceException|stale element reference|"
            r"stale element not found",
            re.IGNORECASE,
        ),
        "category": "synchronization",
        "confidence": 0.99,
        "likely_cause": "The test is using a stale reference to a DOM element.",
        "reasoning": (
            "The error explicitly indicates that the previously located "
            "element is no longer attached to the current DOM."
        ),
        "recommended_investigation": (
            "Inspect DOM refresh behaviour and element lookup timing. "
            "Check whether the element should be located again after "
            "the page updates."
        ),
    },
]


def classify_failure_with_rules(failure):
    """
    Return a classification when a known failure pattern matches.
    Return None when no deterministic rule matches.
    """

    error_messages = [
        step.error_message
        for step in failure.failed_steps
        if step.error_message
    ]

    combined_message = "\n".join(error_messages)

    for rule in RULES:
        match = rule["pattern"].search(combined_message)

        if match:
            evidence = [
                line.strip()
                for line in combined_message.splitlines()
                if line.strip() and rule["pattern"].search(line)
            ]

            return FailureClassification(
                category=rule["category"],
                confidence=rule["confidence"],
                likely_cause=rule["likely_cause"],
                reasoning=rule["reasoning"],
                evidence=evidence or [match.group(0)],
                recommended_investigation=rule[
                    "recommended_investigation"
                ],
                needs_more_evidence=False,
            )

    return None