from langgraph.graph import StateGraph, START, END

from src.investigation.investigation_state import InvestigationState
from src.investigation.execution_loader import load_execution_node
from src.investigation.classification_loader import load_classifications_node
from src.investigation.knowledge_retrieval import retrieve_knowledge_node
from src.investigation.feedback_retrieval import retrieve_feedback_node

def build_investigation_graph():
    """Build the investigation workflow."""

    graph = StateGraph(InvestigationState)

    graph.add_node("load_execution", load_execution_node)
    graph.add_node("load_classifications", load_classifications_node)
    graph.add_node("retrieve_knowledge", retrieve_knowledge_node)
    graph.add_node("retrieve_feedback", retrieve_feedback_node)

    graph.add_edge(START, "load_execution")
    graph.add_edge("load_execution", "load_classifications")
    graph.add_edge("load_classifications", "retrieve_knowledge")
    graph.add_edge("retrieve_knowledge", "retrieve_feedback")
    graph.add_edge("retrieve_feedback", END)

    return graph.compile()