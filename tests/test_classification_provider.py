
import json
from pathlib import Path

import pytest

import scripts.classify_cucumber_failures as batch_module
from src.models.classification_models import FailureClassification
from src.ingestion.cucumber_parser import parse_cucumber_report
from src.models.failure_models import FailureRecord


ROOT = Path(__file__).resolve().parents[1]


def get_first_failure():
    parsed = parse_cucumber_report(
        ROOT / "test_data" / "sample_cucumber.json",
        ROOT / "test_data" / "execution_metadata.json",
    )
    return FailureRecord.model_validate(parsed["failures"][0])


def make_classification():
    return FailureClassification(
        category="locator",
        confidence=0.95,
        likely_cause="The element could not be located.",
        reasoning="The failure indicates an element lookup issue.",
        evidence=["Element was not found"],
        recommended_investigation="Inspect the locator.",
        needs_more_evidence=False,
    )


def test_ollama_provider_is_selected(monkeypatch):
    failure = get_first_failure()
    expected = make_classification()
    calls = {}

    def fake_ollama(received_failure, model=None):
        calls["failure"] = received_failure
        calls["model"] = model
        return expected

    monkeypatch.setattr(
        batch_module,
        "classify_with_ollama",
        fake_ollama,
    )

    result = batch_module.classify_with_provider(
        failure,
        provider="ollama",
        model="qwen-test",
    )

    assert result == expected
    assert calls["failure"] == failure
    assert calls["model"] == "qwen-test"


def test_groq_provider_is_selected(monkeypatch):
    failure = get_first_failure()
    expected = make_classification()
    calls = {}

    def fake_groq(received_failure, model=None):
        calls["failure"] = received_failure
        calls["model"] = model
        return expected

    monkeypatch.setattr(
        batch_module,
        "classify_with_groq",
        fake_groq,
    )

    result = batch_module.classify_with_provider(
        failure,
        provider="groq",
        model="groq-test",
    )

    assert result == expected
    assert calls["failure"] == failure
    assert calls["model"] == "groq-test"


def test_unsupported_provider_is_rejected():
    failure = get_first_failure()

    with pytest.raises(
        ValueError,
        match="Unsupported classification provider",
    ):
        batch_module.classify_with_provider(
            failure,
            provider="unsupported",
        )


def test_rule_based_classification_does_not_call_llm(
    monkeypatch,
    tmp_path,
):
    failure = get_first_failure()
    expected = make_classification()

    monkeypatch.setattr(
        batch_module,
        "parse_cucumber_report",
        lambda *args: {
            "execution_id": failure.execution_id,
            "failures": [failure.model_dump()],
        },
    )

    monkeypatch.setattr(
        batch_module,
        "classify_failure_with_rules",
        lambda received_failure: expected,
    )

    def unexpected_llm_call(*args, **kwargs):
        pytest.fail("LLM should not be called for a rule-based result")

    monkeypatch.setattr(
        batch_module,
        "classify_with_provider",
        unexpected_llm_call,
    )

    output_file = tmp_path / "results.json"
    error_file = tmp_path / "errors.json"

    batch_module.classify_batch(
        report_file=tmp_path / "unused_report.json",
        metadata_file=tmp_path / "unused_metadata.json",
        output_file=output_file,
        error_file=error_file,
        provider="groq",
        model="test-model",
    )

    records = json.loads(output_file.read_text())

    assert len(records) == 1
    assert records[0]["classification_source"] == "rule_based"
    assert records[0]["provider"] == "rule_based"
    assert records[0]["model"] is None
    assert records[0]["classification"]["category"] == "locator"
