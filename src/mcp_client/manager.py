import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

ENV_PATTERN = re.compile(r"\$\{([^}]+)\}")


def _substitute_env(obj):
    if isinstance(obj, str):
        return ENV_PATTERN.sub(lambda m: os.getenv(m.group(1), ""), obj)
    if isinstance(obj, dict):
        return {k: _substitute_env(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_substitute_env(item) for item in obj]
    return obj


def load_mcp_config(config_path: str = "mcp_servers.json") -> dict:
    raw = json.loads(Path(config_path).read_text(encoding="utf-8"))
    return _substitute_env(raw["mcpServers"])


def create_mcp_client(config_path: str = "mcp_servers.json") -> MultiServerMCPClient:
    connections = load_mcp_config(config_path)
    return MultiServerMCPClient(
        connections=connections,
        tool_name_prefix=True,
        handle_tool_errors=True,
    )