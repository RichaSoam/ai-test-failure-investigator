
from langchain_core.output_parsers import PydanticOutputParser

from src.llm.llm_factory import build_llm
from src.models.investigation_models import ScenarioInvestigation


def build_structured_investigator():
    parser = PydanticOutputParser(
        pydantic_object=ScenarioInvestigation
    )

    return build_llm(), parser
