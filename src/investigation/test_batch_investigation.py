
from src.investigation.execution_loader import load_execution_analysis
from src.investigation.classification_loader import load_classifications
from src.investigation.knowledge_retrieval import retrieve_knowledge_node
from src.investigation.feedback_retrieval import retrieve_feedback_node
from src.investigation.batch_investigator import investigate_batch


def main():
    application = "app_a"
    application_version = "2.1"

    # Load execution analysis and all classifications.
    execution = load_execution_analysis()
    classifications = load_classifications()

    if not classifications:
        raise ValueError("No classifications found.")

    print(f"Execution: {execution['execution_id']}")
    print(f"Total classifications loaded: {len(classifications)}")

    # Retrieve application knowledge for all failed scenarios.
    knowledge_state = retrieve_knowledge_node(
        {
            "application": application,
            "application_version": application_version,
            "classifications": classifications,
            "failure_groups": execution.get("failure_groups", []),
        }
    )

    # Retrieve reviewed historical feedback.
    feedback_state = retrieve_feedback_node(
        {
            "application": application,
            "application_version": application_version,
        }
    )

    print(
        "Application knowledge records:",
        len(knowledge_state["application_knowledge"]),
    )
    print(
        "Historical feedback records:",
        len(feedback_state["historical_feedback"]),
    )

    # Investigate all failures. Existing successful investigations
    # will be skipped automatically using the checkpoint.
    result = investigate_batch(
        execution_id=execution["execution_id"],
        application=application,
        application_version=application_version,
        classifications=classifications,
        application_knowledge=knowledge_state["application_knowledge"],
        historical_feedback=feedback_state["historical_feedback"],
    )

    report = result["report"]

    print("\n===== FULL BATCH INVESTIGATION RESULTS =====")
    print("Execution:", report["execution_id"])
    print("Total failures:", report["total_failures"])
    print("Successfully investigated:", report["investigated_failures"])
    print(
        "Insufficient evidence:",
        report["insufficient_evidence_count"],
    )
    print("Investigation errors:", len(result["errors"]))

    print("\n===== SCENARIO RESULTS =====")

    for item in report["investigations"]:
        print(
            item["scenario_id"],
            "|",
            item["predicted_category"],
            "|",
            item["investigation_status"],
            "| Root cause confirmed:",
            item["root_cause_confirmed"],
        )

    if result["errors"]:
        print("\n===== INVESTIGATION ERRORS =====")
        for error in result["errors"]:
            print(
                error["scenario_id"],
                "|",
                error["friendly_message"],
            )

    print("\nDetailed results saved to:")
    print("test_data/investigation_results.json")


if __name__ == "__main__":
    main()
