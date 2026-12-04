
from src.llm.response_normaliser import (
    normalise_investigation_response,
)


def test_recommended_action_string_becomes_list():
    result = normalise_investigation_response({
        "recommended_action": "Check wait condition"
    })

    assert result["recommended_action"] == [
        "Check wait condition"
    ]


def test_recommended_action_list_remains_list():
    result = normalise_investigation_response({
        "recommended_action": [
            "Check wait condition",
            "Capture browser logs",
        ]
    })

    assert result["recommended_action"] == [
        "Check wait condition",
        "Capture browser logs",
    ]


def test_missing_optional_lists_get_empty_defaults():
    result = normalise_investigation_response({})

    assert result["recommended_action"] == []
    assert result["missing_evidence"] == []
    assert result["evidence"] == []
    assert result["alternative_explanations"] == []


def test_alternative_explanation_string_becomes_object():
    result = normalise_investigation_response({
        "alternative_explanations": [
            "The button may have a dynamic locator"
        ]
    })

    assert result["alternative_explanations"] == [
        {
            "explanation": "The button may have a dynamic locator",
            "supporting_evidence": [],
        }
    ]


def test_evidence_string_is_preserved():
    result = normalise_investigation_response({
        "evidence": "Cucumber reported UnknownObjectException"
    })

    assert result["evidence"][0]["description"] == (
        "Cucumber reported UnknownObjectException"
    )


def test_invalid_response_type_is_rejected():
    try:
        normalise_investigation_response("invalid")
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert "JSON object" in str(exc)


def test_empty_evidence_objects_are_discarded():
    from src.llm.response_normaliser import (
        normalise_investigation_response,
    )

    response = {
        "evidence": [
            {
                "source": "error_log",
                "description": "Login button was not found",
                "evidence_type": "failure_report",
            },
            {},
        ]
    }

    result = normalise_investigation_response(response)

    assert len(result["evidence"]) == 1
    assert result["evidence"][0]["source"] == "error_log"
