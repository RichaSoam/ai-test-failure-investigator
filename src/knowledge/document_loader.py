from pathlib import Path
from typing import Any

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE_DIR = ROOT / "knowledge_base"


def infer_metadata(pdf_path: Path) -> dict[str, Any]:
    """
    Infer application and document metadata from the
    knowledge-base folder and filename.
    """

    application = pdf_path.parent.name
    filename = pdf_path.stem.lower()

    document_type_mapping = {
        "application_guide": "application_guide",
        "login_specification": "feature_specification",
        "payment_specification": "feature_specification",
        "known_defects": "known_defect",
        "release_notes": "release_notes",
    }

    module_mapping = {
        "login_specification": "login",
        "payment_specification": "payments",
        "known_defects": "login",
        "release_notes": "payments",
        "application_guide": "general",
    }

    version_mapping = {
        "app_a": "2.1",
        "app_b": "4.0",
    }

    return {
        "application": application,
        "version": version_mapping.get(application, "unknown"),
        "module": module_mapping.get(filename, "general"),
        "document_type": document_type_mapping.get(
            filename,
            "general"
        ),
        "document_id": f"{application.upper()}-{filename.upper()}",
        "source_file": pdf_path.name,
    }


def load_pdf(pdf_path: Path) -> list[dict[str, Any]]:
    """
    Extract text from a PDF, preserving page numbers
    and document metadata.
    """

    reader = PdfReader(str(pdf_path))
    metadata = infer_metadata(pdf_path)

    extracted_pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        text = text.strip()

        if not text:
            continue

        extracted_pages.append({
            "content": text,
            "metadata": {
                **metadata,
                "page_number": page_number,
                "total_pages": len(reader.pages),
            }
        })

    return extracted_pages


def load_knowledge_base() -> list[dict[str, Any]]:
    """
    Load every PDF from the knowledge_base directory.
    """

    if not KNOWLEDGE_DIR.exists():
        raise FileNotFoundError(
            f"Knowledge directory not found: {KNOWLEDGE_DIR}"
        )

    pdf_files = sorted(KNOWLEDGE_DIR.rglob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF documents found in: {KNOWLEDGE_DIR}"
        )

    all_pages = []

    for pdf_path in pdf_files:
        pages = load_pdf(pdf_path)
        all_pages.extend(pages)

        print(
            f"Loaded {pdf_path.relative_to(ROOT)}: "
            f"{len(pages)} pages"
        )

    return all_pages


if __name__ == "__main__":
    documents = load_knowledge_base()

    print("\n========== DOCUMENT LOADING SUMMARY ==========")
    print("Total pages extracted:", len(documents))

    applications = sorted({
        item["metadata"]["application"]
        for item in documents
    })

    print("Applications found:", applications)

    print("\n========== SAMPLE EXTRACTED PAGE ==========")

    if documents:
        sample = documents[0]

        print("Metadata:")
        print(sample["metadata"])

        print("\nExtracted text:")
        print(sample["content"][:500])
