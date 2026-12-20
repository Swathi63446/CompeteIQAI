async def run_discovery(llm, mcp_tools: list, product_idea: str) -> str:
    """Find top 3 direct competitors by calling Exa's web_search_exa tool directly once."""
    # Filter only Exa tools
    exa_tools = [t for t in mcp_tools if t.name.startswith("exa_")]
    if not exa_tools:
        return "ERROR: No Exa tools loaded from MCP."

    # Pick only the fast web search tool (avoid slow multi-step tools like agent_run)
    search_tool = next(
        (t for t in exa_tools if "web_search_exa" in t.name),
        exa_tools[0],
    )

    query = f"top 3 direct competitors for {product_idea} pricing tiers features official website"
    result = await search_tool.ainvoke({"query": query})
    return str(result)