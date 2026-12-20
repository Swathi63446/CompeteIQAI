import asyncio
import sys
import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_google_genai import ChatGoogleGenerativeAI

from src.agent.nodes import run_discovery, run_execution, run_scraping, run_synthesis
from src.mcp_client.manager import create_mcp_client

st.set_page_config(page_title="LaunchLens | Competitive Intelligence", layout="wide")
st.title("LaunchLens — Automated Competitive Intelligence")

if "report" not in st.session_state:
    st.session_state.report = None
if "research_notes" not in st.session_state:
    st.session_state.research_notes = ""
if "publish_log" not in st.session_state:
    st.session_state.publish_log = ""

MODEL_PRIORITY = [
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
]

product_idea = st.text_input(
    "Describe your product or feature launch:",
    placeholder="e.g., Compare 3 AI customer support chatbots for SaaS startups...",
)


def _get_llm(model_name: str = MODEL_PRIORITY[0]):
    return ChatGoogleGenerativeAI(
        model=model_name,
        timeout=30,
        max_retries=1,
    )


async def _run_phase_1(product_idea: str, status_box):
    client = create_mcp_client("mcp_servers.json")
    llm = _get_llm()

    # 1. MCP Tool Discovery
    t0 = time.time()
    status_box.write("⏳ **[Step 1/4]** Connecting to MCP servers (`mcp_servers.json`)...")
    tools = await asyncio.wait_for(client.get_tools(), timeout=60)
    status_box.write(
        f"✅ **[200 OK]** Loaded **{len(tools)}** MCP tools in `{time.time() - t0:.1f}s`."
    )

    # 2. Exa Discovery
    t0 = time.time()
    status_box.write("⏳ **[Step 2/4]** Running **Exa Discovery** (max 45s)...")
    discovery_notes = await asyncio.wait_for(
        run_discovery(llm, tools, product_idea), timeout=45
    )
    status_box.write(
        f"✅ **[200 OK]** Exa Discovery finished in `{time.time() - t0:.1f}s`."
    )

    # 3. Firecrawl Scraping
    t0 = time.time()
    status_box.write("⏳ **[Step 3/4]** Running **Firecrawl Scraping** (max 60s)...")
    scraped_notes = await asyncio.wait_for(
        run_scraping(llm, tools, discovery_notes), timeout=60
    )
    status_box.write(
        f"✅ **[200 OK]** Firecrawl Scraping finished in `{time.time() - t0:.1f}s`."
    )

    research_notes = (
        f"### Discovery (Exa)\n{discovery_notes}\n\n"
        f"### Scraped Details (Firecrawl)\n{scraped_notes}"
    )

    # 4. Gemini Synthesis with automatic 503 fallback
    t0 = time.time()
    report = None
    last_err = None
    for model_name in MODEL_PRIORITY:
        status_box.write(
            f"⏳ **[Step 4/4]** Running **Gemini Synthesis** with `{model_name}`..."
        )
        try:
            current_llm = _get_llm(model_name)
            report = await asyncio.wait_for(
                run_synthesis(current_llm, product_idea, research_notes),
                timeout=35,
            )
            status_box.write(
                f"✅ **[200 OK]** Synthesized with `{model_name}` in `{time.time() - t0:.1f}s`."
            )
            break
        except Exception as err:
            last_err = err
            status_box.write(
                f"⚠️ `{model_name}` failed (`{type(err).__name__}`), trying next model..."
            )

    if report is None:
        raise last_err

    return research_notes, report


async def _run_phase_2(report, status_box):
    client = create_mcp_client("mcp_servers.json")
    llm = _get_llm()

    t0 = time.time()
    status_box.write("⏳ Connecting to Slack MCP server...")
    tools = await asyncio.wait_for(client.get_tools(), timeout=60)

    status_box.write("⏳ Posting digest to Slack `#all-launchlens` (max 60s)...")
    log = await asyncio.wait_for(
        run_execution(llm, tools, report), timeout=60
    )
    status_box.write(f"✅ **[200 OK]** Slack publish finished in `{time.time() - t0:.1f}s`.")
    return log


# Phase 1: Research & Synthesize
if st.button("1. Run Research & Gap Analysis", type="primary", disabled=not product_idea):
    st.session_state.publish_log = ""
    st.session_state.report = None

    with st.status("Running LaunchLens Pipeline...", expanded=True) as status:
        try:
            research_notes, report = asyncio.run(_run_phase_1(product_idea, status))
            st.session_state.research_notes = research_notes
            st.session_state.report = report
            status.update(
                label="Research & Gap Analysis Complete! Ready for HITL Review.",
                state="complete",
                expanded=False,
            )
        except asyncio.TimeoutError:
            status.update(
                label="❌ [408 TIMEOUT] A step hung longer than its time limit.",
                state="error",
                expanded=True,
            )
            st.error("Check which step above is still stuck on ⏳.")
        except Exception as e:
            status.update(
                label=f"❌ [500 ERROR] Pipeline failed: {type(e).__name__}",
                state="error",
                expanded=True,
            )
            st.exception(e)


# Phase 2: Preview & HITL Approval Gate
if st.session_state.report:
    report = st.session_state.report

    with st.expander("Intermediate Research Notes (Raw Exa + Firecrawl Output)"):
        st.write(st.session_state.research_notes)

    st.subheader("Market Overview")
    st.write(report.market_overview)

    st.subheader("Competitor Breakdown")
    for comp in report.competitors:
        with st.expander(f"{comp.name} — {comp.url}", expanded=True):
            st.markdown(f"**Pricing:** {comp.pricing_summary}")
            st.markdown(f"**Positioning Gap:** {comp.positioning_gap}")
            st.markdown("**Core Features:**")
            for feat in comp.core_features:
                st.markdown(f"- {feat}")

    st.subheader("Proposed Linear Backlog Tasks")
    for task in report.recommended_actions:
        st.markdown(f"- **[P{task.priority}] {task.title}**: {task.description}")

    st.warning(
        "Human-in-the-Loop Gate: Review the report above before posting to Slack."
    )
    if st.button("2. Approve & Publish to Slack", type="primary"):
        with st.status("Publishing to Slack...", expanded=True) as pub_status:
            try:
                log = asyncio.run(_run_phase_2(report, pub_status))
                st.session_state.publish_log = log
                pub_status.update(label="Slack Update Complete!", state="complete")
            except asyncio.TimeoutError:
                pub_status.update(label="❌ [408 TIMEOUT] Publish timed out.", state="error")
                st.error("Publishing timed out. Check your Slack token and channel access in `.env`.")
            except Exception as e:
                pub_status.update(label=f"❌ [500 ERROR] {type(e).__name__}", state="error")
                st.exception(e)

if st.session_state.publish_log:
    st.subheader("Sync & Delivery Log (Slack)")
    st.success(st.session_state.publish_log)