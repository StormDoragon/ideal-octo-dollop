"""End-to-end system runner used by the API layer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agent_loop import LoopConfig, run_agent_loop
from basic_agent import CriticAgent, ExecutorAgent, StrategistAgent
from memory_store import ChromaMemoryStore


@dataclass
class StaticGoalProvider:
    """Provides a fixed goal for the duration of one run."""

    goal: str

    def get_current_goal(self) -> str:
        return self.goal


@dataclass
class StepCountGoalChecker:
    """Marks the goal complete after a fixed number of executed steps."""

    required_steps: int = 1
    steps_seen: int = 0

    def goal_completed(self, goal: str) -> bool:
        _ = goal
        self.steps_seen += 1
        return self.steps_seen >= self.required_steps


def generate_new_goal(strategist_agent: StrategistAgent, progress: str) -> str:
    """Generate a follow-up goal from current execution progress."""

    prompt = (
        "What should be the next goal based on progress? "
        "Return one concise goal sentence only. "
        f"Progress: {progress}"
    )
    return strategist_agent.think(prompt).strip()


def reflect(critic_agent: CriticAgent, context: str = "") -> str:
    """Run a reflection step to summarize learning and improvements."""

    reflection = critic_agent.reflect()
    if not context:
        return reflection.strip()

    return f"{reflection.strip()}\n\nContext:\n{context}".strip()


def _run_single_goal(
    goal: str,
    strategist_agent: StrategistAgent,
    executor_agent: ExecutorAgent,
    critic_agent: CriticAgent,
    memory: ChromaMemoryStore,
) -> str:
    """Run one bounded loop cycle for a single goal."""

    return run_agent_loop(
        strategist_agent=strategist_agent,
        executor_agent=executor_agent,
        critic_agent=critic_agent,
        memory=memory,
        goal_provider=StaticGoalProvider(goal=goal),
        goal_checker=StepCountGoalChecker(required_steps=1),
        config=LoopConfig(max_cycles=1, max_steps_per_cycle=5),
    )


def run_full_system(goal: str, api_key: str | None = None) -> dict[str, Any]:
    """Run an orchestrated cycle plus one self-generated follow-up goal."""

    strategist_agent = StrategistAgent(
        role="You are a strategist agent. Provide concise actionable steps.",
        api_key=api_key,
    )
    executor_agent = ExecutorAgent(
        role="You are an executor agent. Execute the requested step.",
        api_key=api_key,
    )
    critic_agent = CriticAgent(
        role="You are a critic agent. Evaluate quality and suggest improvements.",
        api_key=api_key,
    )
    memory = ChromaMemoryStore(collection_name="memory", persist_path=".chroma")

    status = _run_single_goal(
        goal=goal,
        strategist_agent=strategist_agent,
        executor_agent=executor_agent,
        critic_agent=critic_agent,
        memory=memory,
    )

    progress = f"Primary goal '{goal}' finished with status '{status}'."
    next_goal = generate_new_goal(strategist_agent, progress=progress)

    autonomous_status = "skipped-empty-goal"
    if next_goal:
        autonomous_status = _run_single_goal(
            goal=next_goal,
            strategist_agent=strategist_agent,
            executor_agent=executor_agent,
            critic_agent=critic_agent,
            memory=memory,
        )

    reflection = reflect(
        critic_agent,
        context=(
            f"Primary goal: {goal}\n"
            f"Primary status: {status}\n"
            f"Next goal: {next_goal or 'none'}\n"
            f"Autonomous status: {autonomous_status}"
        ),
    )

    return {
        "goal": goal,
        "status": status,
        "next_goal": next_goal,
        "autonomous_status": autonomous_status,
        "reflection": reflection,
    }