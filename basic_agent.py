"""Basic OpenAI-backed agent implementations."""

from __future__ import annotations

from typing import Any

from openai import OpenAI
from memory_store import ChromaMemoryStore
from tool_system import build_default_tool_registry


class BaseAgent:
    """Base class for role-primed agents using OpenAI chat completions."""

    def __init__(
        self,
        role: str,
        model: str = "gpt-4o-mini",
        client: OpenAI | None = None,
        api_key: str | None = None,
    ) -> None:
        self.role = role
        self.model = model
        self.client = client or OpenAI(api_key=api_key)

    def think(self, prompt: str) -> str:
        """Generate a role-aware response for a user prompt."""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.role},
                {"role": "user", "content": prompt},
            ],
        )

        message = response.choices[0].message.content
        return message if message is not None else ""


class StrategistAgent(BaseAgent):
    """Planning-focused agent."""

    def plan(self, goal: str) -> str:
        prompt = f"Break this goal into steps: {goal}"
        return self.think(prompt)


class ExecutorAgent(BaseAgent):
    """Execution-focused agent."""

    def __init__(self, role: str, memory: ChromaMemoryStore | None = None, **kwargs: Any) -> None:
        super().__init__(role, **kwargs)
        self.tools = build_default_tool_registry()
        self.memory = memory

    def execute(self, step: str) -> Any:
        memories = self.memory.query(step) if self.memory else []
        context = "\n".join(memories) or "No prior context."

        prompt = (
            f"Context: {context}\nTask: {step}\n"
            "Decide: use web_search or direct execution? Return ONLY tool name or 'direct'."
        )
        decision = self.think(prompt).strip().lower()

        if "web_search" in decision:
            try:
                return self.tools.run("web_search", step)
            except Exception as e:
                return f"Tool failed: {e}"

        return self.think(f"Execute this with context: {context}\nTask: {step}")


class CriticAgent(BaseAgent):
    """Review-focused agent."""

    def __init__(self, role: str, memory: ChromaMemoryStore | None = None, **kwargs: Any) -> None:
        super().__init__(role, **kwargs)
        self.memory = memory

    def review(self, result: Any) -> str:
        memories = self.memory.query(str(result)) if self.memory else []
        context = "\n".join(memories) or "No prior context."
        prompt = (
            f"Prior context:\n{context}\n\n"
            f"Evaluate this result and suggest improvements: {result}"
        )
        return self.think(prompt)

    def reflect(self) -> str:
        return self.think("What did we learn and how to improve?")
