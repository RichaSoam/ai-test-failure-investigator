
from langchain.tools import tool

from src.knowledge.retriever import search_knowledge
from src.knowledge.feedback_store import get_reviewed_feedback


@tool
def search_application_knowledge(
    query: str,
    application: str,
    application_version: str,
) -> list[dict]:
    """
    Search application specifications, guides and known defects.

    Always provide the application and version to keep retrieval isolated.
    This tool is read-only.
    """

    return search_knowledge(
        query=query,
        application=application,
        version=application_version,
        top_k=3,
    )


@tool
def search_historical_feedback(
    application: str,
    application_version: str,
) -> list[dict]:
    """
    Search human-reviewed historical investigation feedback.

    Returns human corrections only. AI predictions must not be
    treated as confirmed ground truth.
    This tool is read-only.
    """

    return get_reviewed_feedback(
        application=application,
        application_version=application_version,
    )
