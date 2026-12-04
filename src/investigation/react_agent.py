
from langgraph.prebuilt import create_react_agent

from src.llm.llm_factory import build_llm

from src.investigation.tools.investigation_tools import (
    search_application_knowledge,
    search_historical_feedback,
)


SYSTEM_PROMPT = """
INVESTIGATION STATUS RULES:

Choose the investigation status based on the strength of evidence.

1. likely_cause_identified:
   - A plausible explanation is supported by relevant failure evidence,
     application knowledge, or reviewed historical feedback.
   - The explanation is not yet proven.
   - Set root_cause_confirmed to false.

2. insufficient_evidence:
   - Available evidence does not support a meaningful likely explanation.
   - Do not invent a cause to fill the result.
   - Set root_cause_confirmed to false.

3. root_cause_confirmed:
   - Direct, relevant evidence establishes the cause.
   - A classification, known defect description, historical feedback,
     or high confidence score alone is not sufficient.
   - Set root_cause_confirmed to true.

Never mark a likely explanation as a confirmed root cause.
The predicted category is an initial classification and may differ
from the likely cause identified during investigation.
"""

from src.models.investigation_models import ScenarioInvestigation

def build_react_agent():
    llm = build_llm()

    tools = [
        search_application_knowledge,
        search_historical_feedback,
    ]

    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=SYSTEM_PROMPT,
    )

    return agent