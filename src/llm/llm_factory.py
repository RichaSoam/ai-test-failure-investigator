
import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama

load_dotenv()


def build_llm(provider=None, model=None):
    """Create an investigation LLM using independent configuration."""

    selected_provider = (
        provider
        or os.getenv("INVESTIGATION_LLM_PROVIDER")
        or os.getenv("LLM_PROVIDER", "groq")
    ).lower()

    model_name = (
        model
        or os.getenv("INVESTIGATION_LLM_MODEL")
        or os.getenv("LLM_MODEL")
    )

    if not model_name:
        raise ValueError(
            "Investigation LLM model is missing. "
            "Set INVESTIGATION_LLM_MODEL in .env."
        )

    if selected_provider == "groq":
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("GROQ_API_KEY is missing from .env")

        return ChatGroq(
            model=model_name,
            temperature=0,
            api_key=api_key,
            max_tokens=8192,
            reasoning_effort="low",
        )

    if selected_provider == "ollama":
        return ChatOllama(
            model=model_name,
            temperature=0,
        )

    raise ValueError(
        f"Unsupported investigation LLM provider: {selected_provider}"
    )
