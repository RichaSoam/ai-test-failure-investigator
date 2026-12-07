import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.models.classification_models import FailureClassification

SYSTEM_PROMPT = """
You are an experienced QA automation failure investigator.

Classify one failed scenario using only the supplied evidence.

Allowed categories:
- synchronization
- api_backend
- locator
- environment
- test_data
- application_defect
- unknown

Classification guidance:

1. locator:
Use when evidence points to an incorrect, missing, or invalid element locator.
A NoSuchElementException alone does not prove the locator is incorrect.
Consider page state and synchronization as alternative explanations.

2. synchronization:
Use when evidence indicates timing, waiting, asynchronous loading,
stale elements, or transient UI readiness.

3. api_backend:
Use when evidence identifies an API, service, database, or backend failure.

4. environment:
Use for browser, driver, network, infrastructure, or execution environment failures.

5. test_data:
Use when evidence identifies missing, invalid, duplicated, locked,
or inconsistent test data.

6. application_defect:
Use only when evidence demonstrates incorrect application behaviour.
Do not infer an application defect from a test automation exception alone.

7. unknown:
Use when evidence is insufficient to distinguish the categories.

Strict evidence rules:
- Never invent application behaviour, hidden elements, disabled states,
  page states, or previous events.
- Do not claim a root cause is confirmed unless the evidence proves it.
- Separate observed facts from possible explanations.
- Do not treat absence of evidence for other categories as proof.
- Use confidence between 0.0 and 1.0.
- Use lower confidence when multiple explanations remain plausible.
- Set needs_more_evidence=true when additional evidence is required
  to assign a reliable category.
- Do not recommend rerunning or executing tests.

Return only valid JSON matching the supplied schema.
"""

def classify_failure(
    failure,
    model="qwen2.5:3b",
    base_url="http://localhost:11434",
    timeout=180,
):
    """
    Classify one validated FailureRecord using local Ollama.

    Returns:
        FailureClassification
    """

    failure_data = failure.model_dump()

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": json.dumps(failure_data, indent=2),
            },
        ],
        "format": FailureClassification.model_json_schema(),
        "stream": False,
        "options": {
            "temperature": 0,
        },
    }

    request = Request(
        url=f"{base_url.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            response_data = json.loads(
                response.read().decode("utf-8")
            )

    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Ollama HTTP error {exc.code}: {detail}"
        ) from exc

    except URLError as exc:
        raise RuntimeError(
            "Cannot connect to Ollama. "
            "Check that Ollama is running."
        ) from exc

    except TimeoutError as exc:
        raise RuntimeError(
            f"Ollama request timed out after {timeout} seconds."
        ) from exc

    content = response_data.get("message", {}).get("content")

    if not content:
        raise ValueError(
            "Ollama returned an empty classification response."
        )

    try:
        result = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Ollama returned invalid JSON."
        ) from exc

    confidence = result.get("confidence")

    # Normalize percentage-style confidence values.
    if isinstance(confidence, (int, float)) and 1 < confidence <= 100:
        confidence = confidence / 100

    # Safeguard ambiguous Selenium NoSuchElementException failures.
    error_text = "\n".join(
        step.error_message or ""
        for step in failure.failed_steps
    )

    if "NoSuchElementException" in error_text:
        confidence = min(float(confidence), 0.75)

        result["needs_more_evidence"] = True
        result["likely_cause"] = (
            "Selenium could not locate the requested element. "
            "The underlying reason is not established by the available evidence."
        )
        result["reasoning"] = (
            "The exception confirms that Selenium could not find the element "
            "using the supplied locator. The evidence does not establish whether "
            "the locator is incorrect or the page state caused the failure."
        )

        result["evidence"] = [
            line.strip()
            for line in error_text.splitlines()
            if "NoSuchElementException" in line
            or "Unable to locate element" in line
        ]
        result["recommended_investigation"] = (
            "Inspect the page DOM and verify the locator. Check the page state, "
            "navigation sequence, and synchronization conditions before deciding "
            "the underlying cause."
        )

    result["confidence"] = confidence

    return FailureClassification.model_validate(result)
