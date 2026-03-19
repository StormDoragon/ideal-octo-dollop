# Changelog

All notable changes to this project will be documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

v4.1.0 planning – Research Agent, Tavily tool integration, LangGraph migration.

---

## [4.0.0] – 2026-03-19

First numbered release — production-ready multi-agent orchestration.

### Added
- Full autonomous goal loop with reflection & follow-up generation
- Per-request API key support (multi-user friendly, no shared secret)
- Real RAG-style memory retrieval in ExecutorAgent and CriticAgent prompts
- Three autonomy modes: `bounded`, `convergent`, `infinite`
- `GET /health` endpoint returning `{"status": "ok", "version": "4.0.0"}`
- Structured JSON logging via custom `_JsonFormatter`
- `version.py` as single source of truth for version string
- Docker + docker-compose for one-command local deploy
- `.github/workflows/ci.yml` — lint, frontend build, Docker image build on push
- `.github/workflows/release.yml` — auto-push to GHCR on semver tag
- Working Next.js chat-style frontend with goal input, mode selector, reflection score, and version footer
- `pydantic-settings` config with `.env` support (CORS, model, host, port)

### Changed
- All dependencies pinned to stable exact versions
- `CriticAgent` now accepts `memory` and prepends retrieved context to review prompts
- Health endpoint returns `"status": "ok"` (was `"healthy"`)
- Frontend `VERSION` constant bumped to `4.0.0`

### Fixed
- Startup crash when `OPENAI_API_KEY` is missing (graceful 401 with clear message)
- `memory_store.query()` crash on empty ChromaDB collection (guards `n_results`)
- Protocol parameter name mismatch (`task` → `step`) between `agent_loop` and implementations
- React key collision on duplicate log lines in frontend
- Frontend Docker `COPY public*` glob failing when `public/` directory absent

---

## [3.14.7] – 2026-03-14

Pi Day special release.

### Added
- π-themed circular token budget helpers in `memory_store`
- `ConvergentGoalChecker` — loops until critic quality score ≥ 0.95
- Startup banner with π constant
- Version badge and π spinner in frontend
- Reflection quality score display

---

## [0.x] – 2026 (pre-release)

Initial prototype commits establishing the agent stack, API, and frontend skeleton.
