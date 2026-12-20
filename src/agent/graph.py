import logging

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph

from src.agent.nodes import run_discovery, run_execution, run_scraping, run_synthesis
from src.agent.state import LaunchLensState
from src.schemas.models import CompetitiveIntelReport

# Silence repetitive "$schema / additionalProperties is not supported" logs from MCP tool definitions
logging.getLogger("langchain_google_genai._function_utils").setLevel(logging.ERROR)


def _get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model="gemini-3.6-flash")


async def run_research_phase(mcp_tools: list, product_idea: str) -> dict:
    """Phase 1 (Read-Only): Discovery -> Scraping -> Synthesis."""
    llm = _get_llm()

    discovery_notes = await run_discovery(llm, mcp_tools, product_idea)
    scraped_notes = await run_scraping(llm, mcp_tools, discovery_notes)
    research_notes = f"### Discovery (Exa)\n{discovery_notes}\n\n### Scraped Details (Firecrawl)\n{scraped_notes}"

    report = await run_synthesis(llm, product_idea, research_notes)
    return {"research_notes": research_notes, "report": report}


async def run_publish_phase(mcp_tools: list, report: CompetitiveIntelReport) -> str:
    """Phase 2 (Write): Execute workspace updates only after HITL approval."""
    llm = _get_llm()
    return await run_execution(llm, mcp_tools, report)


def build_launchlens_graph(mcp_tools: list):
    """Full compiled LangGraph workflow connecting all 4 modular nodes."""
    llm = _get_llm()

    async def discovery_node(state: LaunchLensState) -> dict:
        notes = await run_discovery(llm, mcp_tools, state["product_idea"])
        return {"research_notes": notes}

    async def scraping_node(state: LaunchLensState) -> dict:
        scraped = await run_scraping(llm, mcp_tools, state["research_notes"])
        combined = f"### Discovery (Exa)\n{state['research_notes']}\n\n### Scraped Details (Firecrawl)\n{scraped}"
        return {"research_notes": combined}

    async def synthesis_node(state: LaunchLensState) -> dict:
        report = await run_synthesis(llm, state["product_idea"], state["research_notes"])
        return {"report": report}

    async def execution_node(state: LaunchLensState) -> dict:
        log = await run_execution(llm, mcp_tools, state["report"])
        return {"publish_log": log}

    workflow = StateGraph(LaunchLensState)
    workflow.add_node("discovery", discovery_node)
    workflow.add_node("scraping", scraping_node)
    workflow.add_node("synthesis", synthesis_node)
    workflow.add_node("execution", execution_node)

    workflow.add_edge(START, "discovery")
    workflow.add_edge("discovery", "scraping")
    workflow.add_edge("scraping", "synthesis")
    workflow.add_edge("synthesis", "execution")
    workflow.add_edge("execution", END)

    return workflow.compile()