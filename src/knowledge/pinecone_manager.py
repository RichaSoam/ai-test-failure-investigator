
import os

from dotenv import load_dotenv
from pinecone import Pinecone

load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")
CLOUD = os.getenv("PINECONE_CLOUD")
REGION = os.getenv("PINECONE_REGION")
EMBEDDING_MODEL = os.getenv("PINECONE_EMBEDDING_MODEL")
DIMENSION = int(os.getenv("PINECONE_EMBEDDING_DIMENSION", "1024"))


def validate_configuration():
    required = {
        "PINECONE_API_KEY": PINECONE_API_KEY,
        "PINECONE_INDEX_NAME": INDEX_NAME,
        "PINECONE_CLOUD": CLOUD,
        "PINECONE_REGION": REGION,
        "PINECONE_EMBEDDING_MODEL": EMBEDDING_MODEL,
    }

    missing = [key for key, value in required.items() if not value]

    if missing:
        raise ValueError(
            f"Missing Pinecone configuration in .env: {missing}"
        )


def create_or_get_index():
    validate_configuration()

    pc = Pinecone(api_key=PINECONE_API_KEY)

    existing_indexes = [
        index.name for index in pc.indexes.list()
    ]

    if INDEX_NAME in existing_indexes:
        print(f"Index already exists: {INDEX_NAME}")
        index_description = pc.indexes.describe(INDEX_NAME)
    else:
        print(f"Creating Pinecone index: {INDEX_NAME}")

        index_description = pc.indexes.create(
            name=INDEX_NAME,
            schema={
                "fields": {
                    "chunk_text": {
                        "type": "string",
                        "embed": {
                            "model": EMBEDDING_MODEL,
                            "dimension": DIMENSION
                        },
                    }
                }
            },
            deployment={
                "deployment_type": "managed",
                "cloud": CLOUD,
                "region": REGION,
            },
        )

        print("Index creation request completed.")

    print("\n========== PINECONE INDEX ==========")
    print("Name:", INDEX_NAME)
    print("Status:", index_description.status)
    print("Host:", index_description.host)
    print("Embedding model:", EMBEDDING_MODEL)

    return pc, index_description


if __name__ == "__main__":
    create_or_get_index()
