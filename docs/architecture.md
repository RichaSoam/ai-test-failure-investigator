# AI Test Failure Investigator — Architecture

## 1. Overview

The AI Test Failure Investigator analyses automated test failures from synthetic Cucumber JSON reports. It combines deterministic rules, LLM-based classification, knowledge retrieval and human review to help QA engineers investigate failures.

The system is advisory. It does not automatically rerun Jenkins jobs, change application environments or modify test code.

## 2. Processing workflow

1. **Input:** Load a Cucumber JSON report and optional execution metadata.
2. **Analysis:** Parse failures, compare scenario results and group related failures.
3. **Classification:** Apply deterministic rules and, where configured, an LLM classifier.
4. **Investigation:** Examine failure evidence and retrieve relevant application knowledge.
5. **Recovery recommendation:** Suggest an appropriate next action.
6. **Safety validation:** Check whether the recommendation meets the configured safety rules.
7. **Human review:** A QA engineer approves or rejects the recommendation.
8. **Feedback and reporting:** Store review decisions and generate JSON or Excel review reports.

## 3. Failure categories

The classifier considers categories including:

- Synchronization or timing issues
- Locator or element identification issues
- API or backend failures
- Environment or service availability
- Test data problems
- Application defects
- Insufficient evidence

A classification is a hypothesis, not proof of root cause.

## 4. LLM and knowledge retrieval

The prototype supports local Ollama and Groq model providers through the LLM factory.

The classification and investigation providers can be configured independently.

Pinecone stores application knowledge in the `qa-knowledge` namespace. Retrieved material can include application guides, specifications, known defects and release notes.

Knowledge retrieval is subject to document relevance and application/version filtering. Weakly relevant retrieval must be treated as a limitation rather than evidence of a confirmed cause.

## 5. Human approval and safety

Recovery recommendations are stored for human review.

- Approval and rejection decisions are recorded.
- Retry recommendations are subject to safety checks.
- The configured retry limit is one.
- Live execution is blocked in this POC.
- Approval does not trigger a Jenkins rerun.
- QA feedback is stored for later evaluation; it does not automatically retrain the model.

## 6. Persistence and reporting

SQLite stores approval and QA feedback records.

The application produces structured JSON outputs and an Excel review report. Streamlit provides the human review interface.

## 7. Technology stack

- Python
- LangChain and LangGraph
- Ollama and Groq
- Pinecone
- Pydantic
- Streamlit
- SQLite
- openpyxl
- pytest

## 8. Known limitations

- LLM results can be incorrect or incomplete.
- External model providers can enforce rate limits.
- Knowledge retrieval quality depends on the available documents.
- A likely cause is not a confirmed root cause without supporting evidence.
- The current POC does not execute live recovery actions or integrate directly with Jenkins.
- Evaluation uses synthetic test data; production performance must be validated using approved data and infrastructure.