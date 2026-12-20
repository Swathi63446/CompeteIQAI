import asyncio
import re


async def run_scraping(llm, mcp_tools: list, discovery_notes: str) -> str:
    """Extract up to 3 URLs from discovery notes and call firecrawl_scrape directly."""
    firecrawl_tools = [t for t in mcp_tools if t.name.startswith("firecrawl_")]
    if not firecrawl_tools:
        return discovery_notes

    scrape_tool = next(
        (t for t in firecrawl_tools if "scrape" in t.name.lower()),
        None,
    )
    if not scrape_tool:
        return discovery_notes

    # Pull up to 3 unique HTTP/HTTPS URLs from Exa discovery output
    raw_urls = re.findall(r"https?://[^\s\)\],\"'>]+", discovery_notes)
    urls = list(dict.fromkeys(raw_urls))[:3]
    if not urls:
        return discovery_notes

    async def _scrape_one(url: str) -> str:
        try:
            res = await asyncio.wait_for(
                scrape_tool.ainvoke(
                    {"url": url, "formats": ["markdown"], "onlyMainContent": True}
                ),
                timeout=20,
            )
            # Cap length per site so Gemini synthesis stays fast
            text = str(res)[:4000]
            return f"#### {url}\n{text}"
        except Exception as e:
            return f"#### {url}\n[Scrape skipped: {type(e).__name__}]"

    results = await asyncio.gather(*(_scrape_one(u) for u in urls))
    return "\n\n".join(results)