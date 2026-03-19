"""End-to-end system runner used by the API layer."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Literal

from agent_loop import LoopConfig, run_agent_loop
from basic_agent import CriticAgent, ExecutorAgent, StrategistAgent
from memory_store import ChromaMemoryStore

logger = logging.getLogger(__name__)

AutonomyMode = Literal["bounded", "convergent", "infinite"]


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


@dataclass
class ConvergentGoalChecker:
    """Asks the critic whether quality > 0.95 after every step."""

    critic_agent: CriticAgent
    max_steps: int = 20
    steps_seen: int = 0

    def goal_completed(self, goal: str) -> bool:
        self.steps_seen += 1
        if self.steps_seen >= self.max_steps:
            return True
        verdict = self.critic_agent.think(
            f"On a scale 0.00–1.00 rate the quality of progress toward: {goal}. "
            "Reply with ONLY the numeric score."
        ).strip()
        try:
            return float(verdict) >= 0.95
        except ValueError:
            return False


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

    if context:
        return critic_agent.think(
            "Reflect on what was learned and how to improve, "
            f"given this session context:\n{context}"
        ).strip()
    return critic_agent.reflect()


def _run_single_goal(
    goal: str,
    strategist_agent: StrategistAgent,
    executor_agent: ExecutorAgent,
    critic_agent: CriticAgent,
    memory: ChromaMemoryStore,
    mode: AutonomyMode = "bounded",
) -> str:
    """Run one loop cycle for a single goal according to *mode*."""

    if mode == "convergent":
        checker = ConvergentGoalChecker(critic_agent=critic_agent)
        cfg = LoopConfig(max_cycles=5, max_steps_per_cycle=10)
    elif mode == "infinite":
        logger.warning(
            "[Executor 3.14] Infinite mode active — running until convergence or interrupt. "
            "Cost warning: exponential token usage possible."
        )
        checker = ConvergentGoalChecker(critic_agent=critic_agent, max_steps=200)
        cfg = LoopConfig(max_cycles=100, max_steps_per_cycle=50)
    else:  # bounded (default)
        checker = StepCountGoalChecker(required_steps=3)
        cfg = LoopConfig(max_cycles=1, max_steps_per_cycle=5)

    return run_agent_loop(
        strategist_agent=strategist_agent,
        executor_agent=executor_agent,
        critic_agent=critic_agent,
        memory=memory,
        goal_provider=StaticGoalProvider(goal=goal),
        goal_checker=checker,
        config=cfg,
    )


def run_full_system(
    goal: str,
    api_key: str | None = None,
    model: str = "gpt-4o-mini",
    mode: str = "bounded",
) -> dict[str, Any]:
    """Run an orchestrated cycle plus one self-generated follow-up goal."""

    _mode: AutonomyMode = mode if mode in ("bounded", "convergent", "infinite") else "bounded"  # type: ignore[assignment]

    strategist_agent = StrategistAgent(
        role="You are a strategist agent. Provide concise actionable steps.",
        model=model,
        api_key=api_key,
    )
    memory = ChromaMemoryStore(collection_name="memory", persist_path=".chroma")
    executor_agent = ExecutorAgent(
        role="You are an executor agent. Execute the requested step.",
        model=model,
        memory=memory,
        api_key=api_key,
    )
    critic_agent = CriticAgent(
        role="You are a critic agent. Evaluate quality and suggest improvements.",
        model=model,
        memory=memory,
        api_key=api_key,
    )
    status = _run_single_goal(
        goal=goal,
        strategist_agent=strategist_agent,
        executor_agent=executor_agent,
        critic_agent=critic_agent,
        memory=memory,
        mode=_mode,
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
            mode=_mode,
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