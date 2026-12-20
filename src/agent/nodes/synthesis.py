from langchain_core.messages import HumanMessage, SystemMessage

from src.agent.prompts import SYNTHESIZE_SYSTEM_PROMPT, build_synthesize_prompt
from src.schemas.models import CompetitiveIntelReport


async def run_synthesis(llm, product_idea: str, research_notes: str) -> CompetitiveIntelReport:
    """Synthesize discovery + scraping notes into a strict Pydantic CompetitiveIntelReport."""
    structured_llm = llm.with_structured_output(
        CompetitiveIntelReport, method="json_schema"
    )
    messages = [
        SystemMessage(content=SYNTHESIZE_SYSTEM_PROMPT),
        HumanMessage(content=build_synthesize_prompt(product_idea, research_notes)),
    ]
    return await structured_llm.ainvoke(messages)