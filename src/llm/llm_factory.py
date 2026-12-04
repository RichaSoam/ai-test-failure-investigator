import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()


def build_llm():
    """Create the configured LLM instance."""

    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    model_name = os.getenv("LLM_MODEL")

    if not model_name:
        raise ValueError("LLM_MODEL is missing from .env")

    if provider == "groq":
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("GROQ_API_KEY is missing from .env")

        return ChatGroq(
            model=model_name,
            temperature=0,
            api_key=api_key,
            max_tokens=8192,
        )

    raise ValueError(
        f"Unsupported LLM provider: {provider}"
    )
