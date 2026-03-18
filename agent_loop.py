"""Core agent loop for orchestrating strategist, executor, critic, and memory agents."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Protocol


class StrategistAgent(Protocol):
    """Plans a sequence of actionable steps for a given goal."""

    def plan(self, goal: str) -> Iterable[str] | str:
        ...


class ExecutorAgent(Protocol):
    """Executes one planned step and returns a result payload."""

    def execute(self, step: str) -> Any:
        ...


class CriticAgent(Protocol):
    """Reviews execution output and returns feedback."""

    def review(self, result: Any) -> str:
        ...


class MemoryStore(Protocol):
    """Persists loop artifacts for retrieval and observability."""

    def store(self, step: str, result: Any, feedback: str) -> None:
        ...


class GoalProvider(Protocol):
    """Provides the current top-priority goal."""

    def get_current_goal(self) -> str:
        ...


class GoalChecker(Protocol):
    """Determines whether the current goal has been completed."""

    def goal_completed(self, goal: str) -> bool:
        ...


@dataclass(frozen=True)
class LoopConfig:
    """Safety constraints for the orchestration loop."""

    max_cycles: int = 100
    max_steps_per_cycle: int = 50


def run_agent_loop(
    strategist_agent: StrategistAgent,
    executor_agent: ExecutorAgent,
    critic_agent: CriticAgent,
    memory: MemoryStore,
    goal_provider: GoalProvider,
    goal_checker: GoalChecker,
    config: LoopConfig | None = None,
) -> str:
    """Run the core planning/execution loop until the goal is completed.

    Returns a status string: "completed" or "max-cycles-reached".
    """

    cfg = config or LoopConfig()

    for _ in range(cfg.max_cycles):
        goal = goal_provider.get_current_goal()
        plan = _normalize_plan(strategist_agent.plan(goal), cfg.max_steps_per_cycle)

        for step in plan:
            result = executor_agent.execute(step)
            feedback = critic_agent.review(result)
            memory.store(step, result, feedback)

            if goal_checker.goal_completed(goal):
                return "completed"

    return "max-cycles-reached"


def _normalize_plan(plan: Iterable[str] | str, max_steps: int) -> list[str]:
    """Convert either a text plan or iterable plan into bounded step list."""

    if isinstance(plan, str):
        return [line.strip("- \t") for line in plan.splitlines() if line.strip()][:max_steps]

    return list(plan)[:max_steps]
