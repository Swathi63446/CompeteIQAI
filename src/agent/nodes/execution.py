import asyncio
import json

from src.schemas.models import CompetitiveIntelReport

TARGET_CHANNEL_NAME = "all-launchlens"


def _extract_text(result) -> str:
    """Safely convert MCP tool output to a string."""
    if isinstance(result, str):
        return result
    if isinstance(result, list):
        parts = []
        for item in result:
            if isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            else:
                parts.append(str(item))
        return "\n".join(parts)
    return str(result)


async def run_execution(llm, mcp_tools: list, report: CompetitiveIntelReport) -> str:
    """Directly list Slack channels, find #all-launchlens, and post the digest (no agent loop)."""
    slack_tools = [t for t in mcp_tools if t.name.startswith("slack_")]
    if not slack_tools:
        return "ERROR: No Slack MCP tools loaded. Check mcp_servers.json."

    list_tool = next((t for t in slack_tools if "list_channels" in t.name.lower()), None)
    post_tool = next((t for t in slack_tools if "post_message" in t.name.lower()), None)

    if not post_tool:
        return f"ERROR: slack_post_message tool not found. Loaded: {[t.name for t in slack_tools]}"

    # Step 1: Find the channel ID for #all-launchlens
    channel_id = None
    if list_tool:
        try:
            raw_channels = await asyncio.wait_for(list_tool.ainvoke({}), timeout=15)
            channels_text = _extract_text(raw_channels)
            data = json.loads(channels_text)
            for ch in data.get("channels", []):
                if ch.get("name") == TARGET_CHANNEL_NAME:
                    channel_id = ch.get("id")
                    break
            if not channel_id:
                found = [c.get("name") for c in data.get("channels", [])]
                return (
                    f"ERROR: Channel '#{TARGET_CHANNEL_NAME}' not found. "
                    f"Available channels: {found}. "
                    f"Make sure the channel exists and your bot is invited (/invite @bot)."
                )
        except Exception as e:
            return f"ERROR listing Slack channels ({type(e).__name__}): {e}"
    else:
        return "ERROR: slack_list_channels tool not found."

    # Step 2: Post the Slack digest directly
    try:
        res = await asyncio.wait_for(
            post_tool.ainvoke(
                {
                    "channel_id": channel_id,
                    "text": report.slack_digest,
                }
            ),
            timeout=15,
        )
        return f"✅ Posted to #{TARGET_CHANNEL_NAME} (`{channel_id}`):\n{_extract_text(res)}"
    except Exception as e:
        return f"ERROR posting to Slack ({type(e).__name__}): {e}"