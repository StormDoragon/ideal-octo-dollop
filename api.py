"""FastAPI layer for running the agent system."""

from __future__ import annotations

import json
import logging
import logging.config
import math
from contextlib import asynccontextmanager
from typing import AsyncIterator, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from system_runner import run_full_system
from version import __version__


class _JsonFormatter(logging.Formatter):
    """Emit log records as single-line JSON for structured log ingestion."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload)


_handler = logging.StreamHandler()
_handler.setFormatter(_JsonFormatter())
logging.basicConfig(level=logging.INFO, handlers=[_handler], force=True)
logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: SecretStr | None = None
    model: str = "gpt-4o-mini"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]


settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    print(f"ideal-octo-dollop v{__version__} starting... π ≈ {math.pi}")
    print("🍰 Agents reporting for infinite approximation duty 🍰")
    if not settings.openai_api_key:
        logger.warning(
            "OPENAI_API_KEY is not set; requests without a per-request api_key will fail."
        )
    yield


app = FastAPI(title="Ideal Octo Dollop API", version=__version__, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunRequest(BaseModel):
    """Request payload for running the full system."""

    goal: str = Field(min_length=1, description="Goal to execute through the agent system")
    api_key: SecretStr | None = Field(
        default=None,
        description="Personal OpenAI API key for this user request",
    )
    mode: Literal["bounded", "convergent", "infinite"] = Field(
        default="bounded",
        description="Autonomy mode: bounded (3-step), convergent (until critic ≥0.95), infinite (until interrupt)",
    )


@app.post("/run")
def run_agent(request: RunRequest) -> dict[str, object]:
    """Run the full multi-agent system for the provided goal."""

    logger.info("Received /run request: goal=%r mode=%r", request.goal, request.mode)
    try:
        request_api_key = request.api_key.get_secret_value() if request.api_key else None
        if not request_api_key and not settings.openai_api_key:
            raise HTTPException(
                status_code=401,
                detail="No API key provided. Set OPENAI_API_KEY in .env or pass api_key in the request body.",
            )
        result = run_full_system(
            request.goal,
            api_key=request_api_key,
            model=settings.model,
            mode=request.mode,
        )
        logger.info("Completed /run for goal=%r status=%r", request.goal, result.get("status"))
        return {"result": result}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("run_full_system failed for goal=%r", request.goal)
        detail = str(exc)
        if "429" in detail or "rate limit" in detail.lower():
            raise HTTPException(
                status_code=429,
                detail="OpenAI rate limit reached. Wait a moment and try again.",
            ) from exc
        if "401" in detail or "authentication" in detail.lower() or "api key" in detail.lower():
            raise HTTPException(
                status_code=401,
                detail="Invalid or missing OpenAI API key.",
            ) from exc
        raise HTTPException(status_code=500, detail=f"run_full_system failed: {exc}") from exc


@app.get("/health")
def health_check() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "version": __version__}