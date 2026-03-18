"""FastAPI layer for running the agent system."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from system_runner import run_full_system

app = FastAPI(title="Ideal Octo Dollop API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunRequest(BaseModel):
    """Request payload for running the full system."""

    goal: str = Field(min_length=1, description="Goal to execute through the agent system")


@app.post("/run")
def run_agent(request: RunRequest) -> dict[str, object]:
    """Run the full multi-agent system for the provided goal."""

    try:
        result = run_full_system(request.goal)
        return {"result": result}
    except Exception as exc:  # pragma: no cover - defensive API boundary
        raise HTTPException(status_code=500, detail=f"run_full_system failed: {exc}") from exc