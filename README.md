# ideal-octo-dollop π v3.14.7

**Pi Day 2026 Release**  
Multi-agent AI orchestration with memory, tools, reflection loops — now baked with extra π flavor.

Current version: **3.14.7** (March 14, 2026 – because why not celebrate with agents that approximate infinity?)

## System Architecture (Big Picture)

This project follows a layered AI-agent architecture with a frontend UI, API gateway, orchestrator brain, specialized agents, tools, and long-term memory.

```mermaid
flowchart TD
	 A[Frontend<br/>Dashboard / Chat UI] --> B[API Layer<br/>FastAPI]
	 B --> C[Agent Orchestrator<br/>Core Brain]
	 C --> D[Multi-Agent System]

	 D --> S[Strategist Agent]
	 D --> E[Executor Agent]
	 D --> R[Research Agent]
	 D --> K[Critic Agent]
	 D --> M[Memory Agent]

	 S --> T[Tools Layer<br/>Skills]
	 E --> T
	 R --> T
	 K --> T
	 M --> T

	 T --> V[Memory System<br/>Vector DB + Logs]
```

## Tech Stack (Keep It Sharp)

### Backend

- Language: Python
- API Framework: FastAPI

### AI

- Provider: OpenAI API (initial integration)

### Memory

- Vector Store: ChromaDB

### Agent Orchestration

- Preferred: LangGraph
- Alternative: Custom orchestration loop

### Frontend

- Framework: Next.js
- Delivery Phase: Later phase

### Hosting

- Frontend: Vercel
- Backend: Railway or Render

## Core: Agent Loop (Heart of System)

```python
while True:
	goal = get_current_goal()

	plan = strategist_agent.plan(goal)

	for step in plan:
		result = executor_agent.execute(step)
		feedback = critic_agent.review(result)
		memory.store(step, result, feedback)

		if goal_completed():
			break
```

Reference implementation: see `agent_loop.py`.

## Basic Agent Implementation

OpenAI-backed baseline agents are implemented in `basic_agent.py`:

- `BaseAgent`: shared `think(prompt)` method using OpenAI Chat Completions.
- `StrategistAgent`: turns a goal into ordered steps.
- `ExecutorAgent`: executes a single step.
- `CriticAgent`: reviews execution output and suggests improvements.

Environment variable required:

- `OPENAI_API_KEY`

## ChromaDB Memory Implementation

ChromaDB-backed memory storage is implemented in [memory_store.py](memory_store.py).

Example:

```python
from agent_loop import run_agent_loop
from basic_agent import CriticAgent, ExecutorAgent, StrategistAgent
from memory_store import ChromaMemoryStore

memory = ChromaMemoryStore(collection_name="memory", persist_path=".chroma")

status = run_agent_loop(
	strategist_agent=StrategistAgent(role="You are a strategist."),
	executor_agent=ExecutorAgent(role="You are an executor."),
	critic_agent=CriticAgent(role="You are a critic."),
	memory=memory,
	goal_provider=...,  # implement GoalProvider
	goal_checker=...,  # implement GoalChecker
)
```

Equivalent store behavior to your snippet:

```python
def store_memory(task, result, feedback):
	memory.store(task, result, feedback)
```

## Tool System (Real Actions)

Real-action tools are implemented in [tool_system.py](tool_system.py).

Included example tool:

- `web_search(query)`: calls DuckDuckGo Instant Answer API and returns JSON.

Quick usage:

```python
from tool_system import build_default_tool_registry

tools = build_default_tool_registry()
result = tools.run("web_search", "latest python release")
print(result.get("AbstractText", "No abstract found"))
```

## API Layer (FastAPI)

FastAPI app is implemented in [api.py](api.py) with a `/run` endpoint.

Request:

```json
{
	"goal": "search latest python release notes"
}
```

Run locally:

```bash
uvicorn api:app --reload
```

Call endpoint:

```bash
curl -X POST "http://127.0.0.1:8000/run" \
	-H "Content-Type: application/json" \
	-d '{"goal":"search latest python release notes"}'
```

The `/run` response includes autonomous follow-up execution:

- `status`: outcome for the requested goal
- `next_goal`: strategist-generated follow-up goal
- `autonomous_status`: outcome for the follow-up goal run
- `reflection`: critic-generated learning and improvement summary

## Frontend (Next.js + Tailwind)

Frontend app lives in [frontend](frontend) and includes:

- Chat interface
- Task dashboard
- Logs + memory viewer

Run frontend locally:

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://127.0.0.1:3000
```

## Autonomy Upgrade (Self-Generated Goals)

Autonomous goal generation is implemented in [system_runner.py](system_runner.py):

```python
def generate_new_goal(strategist_agent, progress):
	return strategist_agent.think("What should be the next goal based on progress? ...")
```

Execution flow now runs:

1. User-provided goal
2. Strategist-generated follow-up goal
3. Critic reflection loop for lessons learned

Reflection loop is implemented in [system_runner.py](system_runner.py):

```python
def reflect(critic_agent, context=""):
	return critic_agent.think("What did we learn and how to improve?")
```

## Layer Breakdown

1. Frontend (Dashboard / Chat UI)
	- User interaction entrypoint.
	- Displays chat, status, plans, and results.

2. API Layer (FastAPI)
	- Request routing, auth, validation, and transport.
	- Exposes endpoints for chat and orchestration events.

3. Agent Orchestrator (Core Brain)
	- Coordinates workflow state and task decomposition.
	- Decides which agent runs, in what order, with what context.

4. Multi-Agent System
	- Strategist Agent: Plans goals, priorities, and sequence.
	- Executor Agent: Performs implementation and tool actions.
	- Research Agent: Gathers information and external context.
	- Critic Agent: Reviews quality, risks, and gaps.
	- Memory Agent: Curates what should be stored or recalled.

5. Tools Layer (Skills)
	- Shared capabilities each agent can invoke.
	- Examples: search, code editing, tests, analysis, integrations.

6. Memory System (Vector DB + Logs)
	- Semantic memory for retrieval (vector store).
	- Structured logs for traceability, audits, and replay.

## Typical Request Flow

1. User sends a request in the frontend.
2. FastAPI forwards it to the orchestrator.
3. The orchestrator delegates across specialized agents.
4. Agents call tools as needed and share intermediate outputs.
5. Memory Agent stores relevant outcomes in vector DB and logs.
6. Final response is returned to the frontend.
