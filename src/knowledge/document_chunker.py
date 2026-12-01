
from typing import Any
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.knowledge.document_loader import load_knowledge_base


CHUNK_SIZE = 500
CHUNK_OVERLAP = 75


def create_text_splitter():
    """
    Create a recursive text splitter.

    It tries to split on paragraph boundaries first,
    then lines, spaces and finally characters.
    """

    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
        add_start_index=True,
    )


def chunk_documents(
    documents: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    Split extracted PDF pages into smaller chunks.

    Every chunk retains its original document metadata
    and page number.
    """

    splitter = create_text_splitter()
    all_chunks = []

    for document in documents:
        content = document["content"]
        metadata = document["metadata"]

        split_documents = splitter.create_documents(
            texts=[content]
        )

        for chunk_number, chunk in enumerate(
            split_documents,
            start=1
        ):
            chunk_metadata = {
                **metadata,
                "chunk_id": (
                    f"{metadata['document_id']}"
                    f"-PAGE-{metadata['page_number']}"
                    f"-CHUNK-{chunk_number:03d}"
                ),
                "chunk_number": chunk_number,
                "start_index": chunk.metadata["start_index"],
                "chunk_size": len(chunk.page_content),
            }

            all_chunks.append({
                "content": chunk.page_content,
                "metadata": chunk_metadata,
            })

    return all_chunks


def main():
    print("Loading PDF documents...")

    documents = load_knowledge_base()

    print("\nCreating document chunks...")

    chunks = chunk_documents(documents)

    print("\n========== CHUNKING SUMMARY ==========")
    print("Extracted pages:", len(documents))
    print("Total chunks:", len(chunks))

    if chunks:
        average_size = sum(
            chunk["metadata"]["chunk_size"]
            for chunk in chunks
        ) / len(chunks)

        print("Average chunk size:", round(average_size, 2))

        print("\n========== SAMPLE CHUNK ==========")

        sample = chunks[0]

        print("Chunk ID:", sample["metadata"]["chunk_id"])
        print("Application:", sample["metadata"]["application"])
        print("Version:", sample["metadata"]["version"])
        print("Source:", sample["metadata"]["source_file"])
        print("Page:", sample["metadata"]["page_number"])
        print("Content:")
        print(sample["content"])


if __name__ == "__main__":
    main()
