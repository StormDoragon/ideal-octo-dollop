"""Basic OpenAI-backed agent implementations."""

from __future__ import annotations

from typing import Any

from openai import OpenAI
from tool_system import web_search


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

    def execute(self, task: str) -> Any:
        if "search" in task.lower():
            return web_search(task)

        prompt = f"Execute this task: {task}"
        return self.think(prompt)


class CriticAgent(BaseAgent):
    """Review-focused agent."""

    def review(self, result: Any) -> str:
        prompt = f"Evaluate this result and suggest improvements: {result}"
        return self.think(prompt)

    def reflect(self) -> str:
        return self.think("What did we learn and how to improve?")
