from typing import Any

from src.investigation.investigation_state import InvestigationState
from src.knowledge.retriever import search_knowledge


def build_scenario_query(
    classification_record: dict[str, Any],
    failure_groups: list[dict[str, Any]],
) -> str:
    """Build a knowledge-search query using available failure evidence."""

    classification = classification_record.get("classification", {})
    scenario_id = classification_record["scenario_id"]

    matching_group = next(
        (
            group
            for group in failure_groups
            if scenario_id in group.get("scenario_ids", [])
        ),
        None,
    )

    query_parts = [
        f"Scenario: {classification_record.get('scenario', '')}",
        f"Feature: {classification_record.get('feature', '')}",
        f"Failure category: {classification.get('category', 'unknown')}",
        f"Likely cause: {classification.get('likely_cause', '')}",
        f"Classification evidence: {' '.join(classification.get('evidence', []))}",
    ]

    if matching_group:
        query_parts.extend([
            f"Exception: {matching_group.get('exception_type', '')}",
            f"Source method: {matching_group.get('source_method', '')}",
        ])

    return "\n".join(part for part in query_parts if part.strip())


def deduplicate_documents(
    documents: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Remove duplicate Pinecone records while preserving result order."""

    unique_documents = []
    seen_ids = set()

    for document in documents:
        document_id = document.get("id")

        # Keep records without an ID rather than accidentally dropping them.
        if not document_id:
            unique_documents.append(document)
            continue

        if document_id not in seen_ids:
            seen_ids.add(document_id)
            unique_documents.append(document)

    return unique_documents


def retrieve_knowledge_node(
    state: InvestigationState,
) -> dict[str, Any]:
    """Retrieve application-specific knowledge for every classified failure."""

    application = state.get("application")
    application_version = state.get("application_version")

    if not application:
        raise ValueError("Application is required for knowledge retrieval")

    if not application_version:
        raise ValueError("Application version is required for knowledge retrieval")

    classifications = state.get("classifications", [])
    failure_groups = state.get("failure_groups", [])

    knowledge_results = []

    for record in classifications:
        query = build_scenario_query(record, failure_groups)

        results = search_knowledge(
            query=query,
            application=application,
            version=application_version,
            top_k=3,
)       
        results = deduplicate_documents(results)

        knowledge_results.append({
            "scenario_id": record["scenario_id"],
            "query": query,
            "documents": results,
        })

    return {
        "application_knowledge": knowledge_results,
        "current_step": "application_knowledge_retrieved",
    }