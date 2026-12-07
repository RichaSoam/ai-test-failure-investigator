# AI Test Failure Investigator

An AI-assisted QA engineering prototype that analyses failed Ruby Cucumber test executions, classifies failures, investigates likely causes using available evidence and application knowledge, and prepares recovery recommendations for human review.

The prototype is designed around a human-in-the-loop workflow. It does not automatically rerun Jenkins jobs or modify application environments.

## Source Code

GitHub repository: https://github.com/RichaSoam/ai-test-failure-investigator

The submission ZIP contains a self-contained snapshot of the source code, documentation, test data and demo evidence.

## 1. Problem

Large automated test suites produce failures from several possible sources:

- Synchronization and timing issues
- Incorrect or outdated element locators
- API and backend failures
- Test environment problems
- Invalid or inconsistent test data
- Application defects
- Insufficient evidence to identify a cause

Manually reviewing every failure takes time and can lead to inconsistent triage. This prototype aims to organise failure evidence, suggest likely causes, and make recovery decisions easier to review.

## 2. Main capabilities

- Parse Cucumber JSON execution reports.
- Generate execution metadata.
- Classify failures using deterministic rules or an LLM.
- Support local Ollama and Groq classification providers.
- Group related failures and compare scenario results.
- Investigate likely causes using failure evidence and retrieved application knowledge.
- Generate recovery recommendations.
- Apply safety checks before a recovery recommendation can be submitted for approval.
- Record human approval or rejection decisions.
- Capture QA feedback for later evaluation.
- Generate Excel recovery-review reports.
- Provide a Streamlit interface for human review.

## 3. Architecture overview

The solution has five logical areas:

1. **Input and analysis:** Cucumber JSON parsing, execution metadata, failure grouping and scenario comparison.
2. **Classification:** deterministic rules and optional LLM classification.
3. **Investigation:** LLM-assisted reasoning supported by retrieved application documentation and historical knowledge.
4. **Recovery governance:** recovery recommendations, safety evaluation and human approval.
5. **Reporting and feedback:** JSON/Excel outputs, review dashboard and QA feedback records.

See [docs/architecture.md](docs/architecture.md) for details.

## 4. Technology

- Python 3.13
- LangChain and LangGraph
- Ollama for local LLM inference
- Groq API for hosted LLM inference
- Pinecone for vector knowledge retrieval
- Pydantic for structured data validation
- Streamlit for the review interface
- SQLite for local approval and feedback records
- openpyxl for Excel reporting
- pytest for automated tests

## 5. Prerequisites

- Python 3.13 or a compatible Python version.
- Git.
- Ollama installed and running if using the local classification provider.
- The `qwen2.5:3b` model pulled into Ollama for the demonstrated local setup.
- A Groq API key for hosted investigation or Groq classification.
- Pinecone credentials and a configured index for knowledge retrieval.

External services are not required merely to inspect the source code or run tests that do not call those services.

## 6. Setup

Clone or extract the project and enter its root directory.

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate