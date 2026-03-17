# Agent Topology Benchmarker

Benchmark multi-agent orchestration topologies against a single-agent baseline. Runs the same synthesis task through four topologies, records cost (tokens), latency, and LLM-judged quality, and appends results to `results.json`.

## Task

Given 3 short source documents on a topic (e.g. conflicting takes on remote work productivity), produce a 400–500 word synthesis that captures **agreements** and **contradictions**.

## Stack

- Python 3.11+
- [Anthropic SDK](https://pypi.org/project/anthropic/) only (no LangChain/LlamaIndex)
- Model: `claude-sonnet-4-20250514`
- Results: append-only `benchmarker/results.json`

## Setup

```bash
cd /path/to/multi-agent-orchestrator
pip install -r requirements.txt
```

Put your API key in a `.env` file in the project root (or set `ANTHROPIC_API_KEY` in your environment):

```
ANTHROPIC_API_KEY=your_key
```

## Usage

From the **project root** (parent of `benchmarker/`):

```bash
# Run a single topology
python -m benchmarker.main --topology single
python -m benchmarker.main --topology star
python -m benchmarker.main --topology pipeline
python -m benchmarker.main --topology mesh

# Run all four concurrently; then score comparatively in one judge call
python -m benchmarker.main --all

# Emit one JSON object per completed topology to stdout (for dashboard/streaming)
python -m benchmarker.main --all --json-lines
```

Or from inside `benchmarker/`:

```bash
cd benchmarker
python main.py --topology single
python main.py --all
```

## Topologies

| Topology | Description |
|----------|-------------|
| **single** | Baseline: one agent reads all 3 docs and produces the synthesis. |
| **star** | Orchestrator plans work → 3 workers in parallel → orchestrator synthesizes. |
| **pipeline** | Drafter → Critic → Refiner (chain). |
| **mesh** | 3 agents each write a take → round 2: each reads the other two and updates → aggregator produces final synthesis (2 rounds max). |

## Output

- **Console**: With `--all`, each topology prints a completion line as it finishes, then all candidates are scored comparatively (side-by-side) in one judge call, then a comparison table is printed. With `--json-lines`, status events are printed for both completion and scoring.
- **results.json**: Results are stored **by network type**: `{ "single": [...], "star": [...], "pipeline": [...], "mesh": [...] }`. Each run appends to its topology’s list. With `--all`, results are written as each topology completes.

## Dashboard (shadcn + React)

A web dashboard visualizes topologies and shows all runs by network type.

**Stack**: Vite, React, TypeScript, [shadcn/ui](https://ui.shadcn.com/), Tailwind CSS.

**Development** (API + frontend):

```bash
# Terminal 1: API server (serves /api/results and, when built, the dashboard)
pip install -r requirements.txt
python -m benchmarker.server

# Terminal 2: Frontend dev server (with proxy to API)
cd dashboard && npm install && npm run dev
```

Open **http://localhost:5173**. The dashboard fetches `/api/results` (proxied to the Flask server). It auto-refreshes every 5 seconds.

**Production**: Build the dashboard and run only the server:

```bash
cd dashboard && npm run build
cd .. && python -m benchmarker.server
```

Then open **http://127.0.0.1:5000**. The server serves the built app and the API.

**Dashboard features**:
- **Power BI-style workspace**: KPI cards, trend chart, and throughput chart.
- **Networks**: Diagrams for single, star, pipeline, mesh.
- **Results**: Matrix/table of runs with topology filtering.
- **Topology Explorer Playback**: Real-time/polled run trace playback of agent interactions and final aggregated output.

**Dashboard tests**:

```bash
cd dashboard && npm test
```

## Trace logging

Each run now logs interaction traces to `benchmarker/traces.json`:

- Per-agent events across all topologies (planning, worker outputs, critique/refinement, mesh rounds).
- Final aggregated/coalesced synthesis output.
- Run lifecycle status (`running`, `completed`, `failed`) and timestamps.

The Flask API exposes these traces via:

- `GET /api/traces`

The Flask API also supports launching jobs from the dashboard:

- `POST /api/run`
  - Body:
    - Single topology:
      - `{"topology":"single|star|pipeline|mesh","judge":true,"params":{...}}`
    - All topologies:
      - `{"topology":"all","params":{"single":{...},"star":{...},"pipeline":{...},"mesh":{...}}}`
  - Response includes the completed run result(s), which are also appended to `results.json`.

Supported topology parameters:

- `single`: `max_tokens`
- `star`: `worker_count`, `planner_max_tokens`, `worker_max_tokens`, `final_max_tokens`
- `pipeline`: `draft_max_tokens`, `critique_max_tokens`, `refine_max_tokens`
- `mesh`: `agent_count`, `rounds`, `agent_max_tokens`, `final_max_tokens`

## Project layout

```
benchmarker/
├── main.py           # CLI: --topology <name> | --all
├── server.py         # Flask API + optional static dashboard
├── task.py           # TASK_PROMPT, SOURCE_DOCS, SYNTHESIS_RUBRIC
├── topologies/
│   ├── single.py     # One-agent baseline
│   ├── star.py       # Orchestrator + 3 parallel workers
│   ├── pipeline.py   # Drafter → Critic → Refiner
│   └── mesh.py       # 3 agents + message board, 2 rounds + aggregator
├── judge.py          # LLM-as-judge scoring (0–10)
├── runner.py         # run_topology() → BenchmarkResult
├── logger.py         # Append result to results.json (by topology)
└── results.json      # { "single": [...], "star": [...], ... }
dashboard/             # React + shadcn frontend
├── src/
│   ├── components/   # ui (shadcn), NetworkDiagram
│   ├── types.ts
│   └── App.tsx
└── ...
```

## Tests

```bash
python -m pytest tests/ -v
```
# multi-agent-orchestrator
