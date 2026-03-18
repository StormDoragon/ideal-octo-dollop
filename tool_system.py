"""Tool system for real actions that agents can invoke."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable
from urllib.parse import quote_plus

import requests


ToolHandler = Callable[..., Any]


@dataclass(frozen=True)
class Tool:
    """Represents a callable tool with human-readable metadata."""

    name: str
    description: str
    handler: ToolHandler


class ToolRegistry:
    """Registers and executes tools by name."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, name: str, description: str, handler: ToolHandler) -> None:
        if name in self._tools:
            raise ValueError(f"Tool already registered: {name}")
        self._tools[name] = Tool(name=name, description=description, handler=handler)

    def run(self, name: str, *args: Any, **kwargs: Any) -> Any:
        tool = self._tools.get(name)
        if tool is None:
            available = ", ".join(sorted(self._tools)) or "none"
            raise KeyError(f"Unknown tool: {name}. Available tools: {available}")
        return tool.handler(*args, **kwargs)

    def list_tools(self) -> list[dict[str, str]]:
        return [
            {"name": tool.name, "description": tool.description}
            for tool in sorted(self._tools.values(), key=lambda item: item.name)
        ]


def web_search(query: str, timeout_seconds: float = 10.0) -> dict[str, Any]:
    """Search DuckDuckGo's instant answer API and return parsed JSON."""

    encoded_query = quote_plus(query)
    url = f"https://api.duckduckgo.com/?q={encoded_query}&format=json&no_html=1"
    response = requests.get(url, timeout=timeout_seconds)
    response.raise_for_status()
    return response.json()


def build_default_tool_registry() -> ToolRegistry:
    """Create a default registry with common real-action tools."""

    registry = ToolRegistry()
    registry.register(
        name="web_search",
        description="Search the web via DuckDuckGo instant answer API",
        handler=web_search,
    )
    return registry