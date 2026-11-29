
from src.analysis.failure_grouper import (
    extract_error_signature,
    group_failures,
)


def test_extract_error_signature():
    error = (
        "Watir::Exception::UnknownObjectException: "
        "Login button was not found\n"
        "from /synthetic/project/features/step_definitions/"
        "common_steps.rb:42:in `click_element'"
    )

    result = extract_error_signature(error)

    assert result["exception_type"] == (
        "Watir::Exception::UnknownObjectException"
    )
    assert result["source_method"] == "common_steps.rb:click_element"


def test_group_related_failures():
    failures = [
        {
            "scenario_id": "login;scn-003",
            "feature": "User Login",
            "scenario": "Login with blank username",
            "uri": "features/login.feature",
            "line": 16,
            "failed_steps": [
                {
                    "error_message": (
                        "Watir::Exception::UnknownObjectException: "
                        "Login button was not found\n"
                        "from /project/common_steps.rb:42:in "
                        "`click_element'"
                    )
                }
            ],
        },
        {
            "scenario_id": "login;scn-008",
            "feature": "User Login",
            "scenario": "Login with invalid password",
            "uri": "features/login.feature",
            "line": 40,
            "failed_steps": [
                {
                    "error_message": (
                        "Watir::Exception::UnknownObjectException: "
                        "Login button was not found\n"
                        "from /project/common_steps.rb:42:in "
                        "`click_element'"
                    )
                }
            ],
        },
    ]

    groups = group_failures(failures)

    assert len(groups) == 1
    assert groups[0]["scenario_count"] == 2
    assert groups[0]["relationship"] == "potentially_related"
    assert groups[0]["root_cause_confirmed"] is False


def test_unrelated_failures_create_separate_groups():
    failures = [
        {
            "scenario_id": "SCN-001",
            "failed_steps": [
                {
                    "error_message": (
                        "Watir::Exception::UnknownObjectException: "
                        "Button missing\n"
                        "from /project/common_steps.rb:42:in "
                        "`click_element'"
                    )
                }
            ],
        },
        {
            "scenario_id": "SCN-002",
            "failed_steps": [
                {
                    "error_message": (
                        "Net::ReadTimeout: Request timed out\n"
                        "from /project/api_steps.rb:20:in "
                        "`send_request'"
                    )
                }
            ],
        },
    ]

    groups = group_failures(failures)

    assert len(groups) == 2

