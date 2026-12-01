import os
from typing import Any

from dotenv import load_dotenv
from pinecone import Pinecone

load_dotenv()

API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")
NAMESPACE = os.getenv("PINECONE_NAMESPACE", "qa-knowledge")

DEFAULT_TOP_K = 5


def get_index():
    if not API_KEY or not INDEX_NAME:
        raise ValueError("Pinecone configuration missing in .env")

    pc = Pinecone(api_key=API_KEY)
    return pc.Index(INDEX_NAME)


def build_filter(
    application: str,
    version: str | None = None,
) -> dict[str, Any]:
    metadata_filter = {
        "application": {"$eq": application}
    }

    if version:
        metadata_filter["version"] = {"$eq": str(version)}

    return metadata_filter

def search_knowledge(
    query: str,
    application: str,
    version: str | None = None,
    top_k: int = DEFAULT_TOP_K,
) -> list[dict[str, Any]]:

    if not query.strip():
        raise ValueError("Search query cannot be empty")

    if not application.strip():
        raise ValueError("Application cannot be empty")

    if top_k < 1:
        raise ValueError("top_k must be at least 1")

    index = get_index()

    search_results = index.documents.search(
        namespace=NAMESPACE,
        score_by=[
            {
                "type": "embed",
                "field": "chunk_text",
                "query": query,
            }
        ],
        top_k=top_k,
        filter=build_filter(application, version),
        include_fields=[
            "chunk_text",
            "application",
            "version",
            "document_type",
            "document_id",
            "source_file",
            "page_number",
            "chunk_number",
        ],
    )

    results = []

    for hit in search_results.matches:
        results.append({
            "id": hit.id,
            "score": hit.score,
            "content": hit.get("chunk_text", ""),
            "application": hit.get("application"),
            "version": hit.get("version"),
            "document_type": hit.get("document_type"),
            "document_id": hit.get("document_id"),
            "source_file": hit.get("source_file"),
            "page_number": hit.get("page_number"),
            "chunk_number": hit.get("chunk_number"),
        })

    return results

def print_results(results: list[dict[str, Any]]) -> None:
    print("\n========== RETRIEVAL RESULTS ==========")
    print("Results found:", len(results))

    for number, result in enumerate(results, start=1):
        print(f"\n--- Result {number} ---")
        print("ID:", result["id"])
        print("Score:", result["score"])
        print("Application:", result["application"])
        print("Version:", result["version"])
        print("Document:", result["document_id"])
        print("Source:", result["source_file"])
        print("Page:", result["page_number"])
        print("Content:", result["content"])


def main():
    query = "How are payment requests protected against duplicate processing?"

    results = search_knowledge(
        query=query,
        application="app_b",
        version="4.0",
        top_k=5,
    )

    print_results(results)

    # Safety check: ensure no other application's content is returned.
    incorrect_results = [
        result for result in results
        if result["application"] != "app_b"
    ]

    if incorrect_results:
        raise AssertionError(
            "Application isolation failed: App B search returned "
            "documents from another application."
        )

    print("\nApp B isolation check passed.")


if __name__ == "__main__":
    main()