import os

from dotenv import load_dotenv
from pinecone import Pinecone

from src.knowledge.document_loader import load_knowledge_base
from src.knowledge.document_chunker import chunk_documents

load_dotenv()

API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")
NAMESPACE = os.getenv("PINECONE_NAMESPACE", "qa-knowledge")

BATCH_SIZE = 50


def get_pinecone_index():
    if not API_KEY or not INDEX_NAME:
        raise ValueError("Pinecone configuration missing in .env")

    pc = Pinecone(api_key=API_KEY)
    return pc.Index(INDEX_NAME)


def prepare_records(chunks):
    records = []

    for chunk in chunks:
        metadata = chunk["metadata"]

        records.append({
            "_id": metadata["chunk_id"],
            "chunk_text": chunk["content"],
            "application": metadata["application"],
            "version": str(metadata["version"]),
            "document_type": metadata["document_type"],
            "document_id": metadata["document_id"],
            "source_file": metadata["source_file"],
            "page_number": int(metadata["page_number"]),
            "chunk_number": int(metadata["chunk_number"]),
        })

    return records



def upsert_records(index, records):
    total_records = len(records)

    for start in range(0, total_records, BATCH_SIZE):
        batch = records[start:start + BATCH_SIZE]

        response = index.documents.upsert(
            namespace=NAMESPACE,
            documents=batch
        )

        print(
            f"Submitted batch: {len(batch)} documents"
        )

        if hasattr(response, "upserted_count"):
            print("Accepted:", response.upserted_count)


def main():
    print("Loading PDF pages...")
    documents = load_knowledge_base()

    print("Creating chunks...")
    chunks = chunk_documents(documents)

    print("Preparing documents...")
    records = prepare_records(chunks)

    print("Connecting to Pinecone...")
    index = get_pinecone_index()

    print("Uploading documents...")
    upsert_records(index, records)

    print("\n========== UPSERT SUMMARY ==========")
    print("Pages loaded:", len(documents))
    print("Chunks prepared:", len(chunks))
    print("Documents submitted:", len(records))
    print("Index:", INDEX_NAME)
    print("Namespace:", NAMESPACE)


if __name__ == "__main__":
    main()