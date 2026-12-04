
from src.investigation.execution_loader import load_execution_analysis
from src.investigation.classification_loader import load_classifications
from src.investigation.investigation_processor import investigate_scenario
from src.investigation.investigation_state import InvestigationState


def main():
    application = "app_a"
    application_version = "2.1"

    execution = load_execution_analysis()
    classifications = load_classifications()

    # Start with one scenario to validate the complete agent workflow.
    target_scenario_id = "login;scn-003"

    classification_record = next(
        (
            record for record in classifications
            if record["scenario_id"] == target_scenario_id
        ),
        None,
    )

    if classification_record is None:
        raise ValueError(
            f"Classification not found: {target_scenario_id}"
        )

    from src.knowledge.retriever import search_knowledge
    from src.knowledge.feedback_store import get_reviewed_feedback

    classification = classification_record["classification"]

    query = (
        f"Scenario: {classification_record.get('scenario', '')}\n"
        f"Feature: {classification_record.get('feature', '')}\n"
        f"Category: {classification.get('category', '')}\n"
        f"Likely cause: {classification.get('likely_cause', '')}\n"
        f"Evidence: {' '.join(classification.get('evidence', []))}"
    )

    knowledge = search_knowledge(
        query=query,
        application=application,
        version=application_version,
        top_k=3,
    )

    feedback = get_reviewed_feedback(
        application=application,
        application_version=application_version,
    )

    result = investigate_scenario(
        classification_record=classification_record,
        application=application,
        application_version=application_version,
        knowledge_records=knowledge,
        historical_feedback=feedback,
    )

    print("\n===== SINGLE SCENARIO INVESTIGATION =====")
    print("Execution:", execution["execution_id"])
    print("Scenario:", result["scenario_id"])
    print("Predicted category:", result["predicted_category"])
    print("Likely cause:", result["likely_cause"])
    print("Confidence:", result["confidence"])
    print("Investigation status:", result["investigation_status"])
    print("Root cause confirmed:", result["root_cause_confirmed"])

    print("\nEvidence:")
    for evidence in result["evidence"]:
        print("-", evidence["source"], ":", evidence["description"])

    print("\nAlternative explanations:")
    for alternative in result["alternative_explanations"]:
        print("-", alternative["explanation"])

    print("\nMissing evidence:")
    for item in result["missing_evidence"]:
        print("-", item)

    for index, action in enumerate(
        result["recommended_action"], start=1
    ):
        print(f"{index}. {action}")


if __name__ == "__main__":
    main()
