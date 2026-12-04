from src.knowledge.feedback_store import (
    create_tables,
    save_feedback,
    get_feedback_by_scenario,
    get_reviewed_feedback,
)


def main():
    create_tables()

    print("Saving synthetic feedback...")

    feedback_id = save_feedback(
        execution_id="EXEC-TEST-001",
        scenario_id="login;scn-003",
        application="app_a",
        application_version="2.1",
        ai_predicted_category="locator",
        human_corrected_category="synchronization",
        human_reviewed=True,
        review_notes=(
            "Synthetic test: human review identified "
            "a synchronization issue."
        ),
        ai_recommendation="Consider a controlled retry",
        human_decision="approved",
        rerun_outcome="passed",
    )

    print("Saved feedback ID:", feedback_id)

    print("\nRetrieving scenario feedback...")

    scenario_feedback = get_feedback_by_scenario(
        "login;scn-003"
    )

    for record in scenario_feedback:
        print(record)

    print("\nRetrieving reviewed App A feedback...")

    reviewed_feedback = get_reviewed_feedback(
        application="app_a",
        application_version="2.1",
    )

    print("Reviewed records found:", len(reviewed_feedback))

    for record in reviewed_feedback:
        print(
            record["scenario_id"],
            record["ai_predicted_category"],
            "->",
            record["human_corrected_category"],
        )


if __name__ == "__main__":
    main()