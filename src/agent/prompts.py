SYNTHESIZE_SYSTEM_PROMPT = (
    "You are a Principal Product Strategist. Synthesize raw market research "
    "into a structured CompetitiveIntelReport."
)


def build_research_prompt(product_idea: str) -> str:
    return (
        f"Find the top 3 direct competitors for: {product_idea}.\n"
        "1. Use Exa tools to discover competitor domains and recent launches.\n"
        "2. Use Firecrawl tools to scrape their landing and pricing pages.\n"
        "Return detailed raw findings with URLs, pricing tiers, and features."
    )


def build_synthesize_prompt(product_idea: str, research_notes: str) -> str:
    return f"Product Idea: {product_idea}\n\nRaw Research:\n{research_notes}"


def build_publish_prompt(report) -> str:
    tasks = [t.model_dump() for t in report.recommended_actions]
    return (
        "Execute all three workspace updates using your MCP tools:\n"
        "1. Notion: Find the 'LaunchLens Reports' page and append a structured competitive intelligence report.\n"
        f"2. Linear: Create issues in the default team for these tasks: {tasks}\n"
        f"3. Slack: Post this summary to the '#all-launchlens' channel:\n{report.slack_digest}\n\n"
        f"Full Report JSON:\n{report.model_dump_json(indent=2)}"
    )