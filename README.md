# motor-deepagent

**Terminal-first AI engineering agent for general electric motor design: PyMotorCAD simulation, spec-driven optimization, local parameter RAG, paper/concept ingestion, and cross-session project memory.**

Built on **LangChain DeepAgents**, **LangGraph**, **PyMotorCAD (`ansys.motorcad.core`)**, **FastEmbed + sqlite-vec**, **LangSmith**, **Tavily**, **Rich**, and **Prompt Toolkit**.

> The agent is machine-general (SynRM, PMSM/IPM, induction, BLDC, ...). The current
> project's targets, bounds, and constraints come from the active project folder
> (`$MOTOR_PROJECT` -> `workspace/projects/active.json` -> legacy `workspace/specs/active.json`).
> Create one with `/project new <slug>` and switch with `/project use <slug>`.
> An example template (`synrm_45kw`) ships under `workspace/specs/` for reference only.

---

## Demo

### Terminal Agent

![Terminal Agent Demo](assets/terminal_agent.gif)

### Agent Brain: LLM Wiki & Knowledge System

![Agent Brain Demo](assets/terminal_agent_brain.gif)

---

## System Architecture

```mermaid
flowchart TD
    CLI["<b>User / Terminal CLI</b><br/>apps/cli/<br/><br/>Rich Markdown & Live Token Stream<br/>Ctrl+O Expanded Tool Details<br/>Ctrl+C Session Memory Interrupts<br/>Dynamic Task Status & Toolbar<br/>Slash Commands: /hitl /model ..."]

    ORCH["<b>DeepAgent Orchestrator</b><br/>factory.py, tracing.py<br/><br/>System Prompt & Anti-Hallucination<br/>Read-Only motor-explore Subagent<br/>Early Context Compaction & LangSmith"]

    MCAD["<b>PyMotorCAD Execution</b><br/>execution.py, motor/<br/><br/>Guarded Scripts & Safety Scan<br/>Queued Mutex, Budget & Ledger<br/>Spec Validation & Auto-Scoring"]

    RES["<b>Research Subgraph</b><br/>LangGraph Pipeline<br/><br/>normalize<br/>collect<br/>synthesize"]

    FS["<b>Parameter RAG, Wiki & Memory</b><br/>parameter_search.py, wiki/, search/<br/><br/>BGE-small + sqlite-vec Parameter RAG<br/>Paper Ingestion & Project Memory<br/>Scoped Wiki, HITL Delete & Tavily"]

    CLI --> ORCH
    ORCH --> MCAD
    ORCH --> RES
    ORCH --> FS
```

---

## Key Features

### 1. PyMotorCAD Script Creation & Guarded Execution
- **Unified 1-Turn Code Execution**: `execute_generated_motorcad_code` creates, scans, executes, and auto-logs Python simulation scripts in a single agent turn.
- **Safety Scan**: generated code is statically scanned (strings/comments stripped); destructive filesystem ops, process spawning, network/exfiltration, and dynamic exec are blocked before anything runs.
- **Queued Mutex**: Motor-CAD is single-instance; overlapping calls queue-wait briefly and return `busy` instead of corrupting a solve.
- **Solve Budget + Breaker**: FEA solves consume a per-session budget (default 200); N consecutive failures trip a circuit breaker (`/budget`, `/budget reset`).
- **Experiment Ledger & Auto-Scoring**: scripts print `CANDIDATE_RESULT: {...}` per candidate; the wrapper auto-logs into the active project's `workspace/projects/<slug>/ledger.jsonl` (`MOTOR_LEDGER_DIR` override supported) and auto-scores when enabled (`/score on|off`, `$MOTOR_AUTO_SCORE`).
- **HITL-Gated Deletion & Opt-in Run Approval**: destructive file operations are blocked in generated scripts; file deletion is only available through the HITL-gated `delete_file` tool. Set `MOTORCAD_REQUIRE_APPROVAL=1` to gate every script run behind terminal approval.
- **Resource Protection**: Subprocess timeouts clamped 60-3600 s (FEA solves need >= 600 s).

### 1b. Spec-Driven Motor Design (`src/motor/`, `workspace/projects/`)
- **Machine Specs**: targets, parameter bounds, ordering/min/max constraints, locked params, and operating point live in JSON (`workspace/projects/<slug>/spec.json`); new machines need a new project folder, no code. `workspace/specs/` holds the example template only.
- **`validate_motor_params` / `batch_validate_params`**: single source of truth for geometry checks, called before every solve.
- **`score_motor_result` / `batch_score_results`**: computed spec compliance (objective + pass/fail), called after solves or on demand.
- **Seeded Sweeps**: `src.motor.sweep` (`latin_hypercube`, `neighbors`, `has_converged`, `clamp`) makes Phase-1/Phase-2 reproducible.

### 2. Local Parameter RAG, Read-Only Explorer & Native Filesystem
- **DeepAgents Built-in Filesystem (`RobustFilesystemBackend`)**: `grep`, `read_file`, `write_file`, `edit_file`, `ls`, `glob` with full Windows path compatibility (`src/agent/fs_paths.py`).
- **Parameter RAG** (`src/parameter_search.py`, `workspace/wiki/motorcad/parameter_database/`): 13,000+ Motor-CAD parameters across 140 categories indexed locally with `BAAI/bge-small-en-v1.5` + `sqlite-vec`. Parameter lookups (exact names, descriptions, units, input/output role, and batches) route through the dedicated read-only tools `search_motorcad_parameters` and `search_motorcad_parameters_many` (with exact-sheet fallback if the index has not been built yet). `wiki_tool(action="search", scope="parameters", ...)` remains as a compatibility entry point.
- **Read-Only `motor-explore` Subagent**: handles parameter lookups, wiki reads, project-note recall, and candidate pre-checks using read-only tools only (`search_motorcad_parameters`, `search_motorcad_parameters_many`, `wiki_read_tool`, `recall_project_notes`, `research_subgraph`, `validate_motor_params`, `score_motor_result`) — no write, delete, web, or Motor-CAD execution tools.

### 2b. Engineering Wiki: Paper Ingestion, Concept Linking & Project Memory
- **Scoped Wiki Writes**: `wiki_tool` protects immutable `raw/`, `motorcad/parameter_database/`, and `.obsidian/` paths from routine writes, serializes concurrent writes per file, and invalidates both wiki search and research synthesis caches on update.
- **Paper Ingestion (`ingest_paper_to_wiki`)**: reads immutable `raw/` papers without modifying them, computes a stable identity (DOI or SHA-256 fingerprint) for idempotent updates, anchors technical claims to page/equation/figure/table, verifies Motor-CAD parameter mappings through parameter RAG, and links or updates matching concept pages under `workspace/wiki/concepts/`.
- **Project Memory (`record_project_note` / `recall_project_notes`)**: stores durable narrative notes (decisions, runs, failures, observations) under `workspace/wiki/projects/<slug>/`, keyed by stable references, linked to `spec.json` / `ledger.jsonl` / artifacts, with explicit hypothesis labeling and active-project isolation on recall.

### 3. Async Research Subgraph
- **2-Stage LangGraph Pipeline**: `normalize_question` -> `collect_context` -> `synthesize_research_report`.
- **Context Explosion Protection**: Strict relevance filtering + 1 MB per-file cap on wiki reads.
- **LLM Fallback**: research calls retry on cheap provider models before failing.
- **Exposed as async tool** (`research_subgraph`); non-blocking relative to the main orchestrator.

### 3b. Multi-Provider LLM Layer
- **Direct static-key client** (no session/OAuth flows): `LLM_PROVIDER=zen` (paid tier), `openrouter` (free `:free` models via API), `nim` (free NVIDIA NIM key), or `groq` (free tier). One-var switch; `LLM_BASE_URL` follows the provider unless explicitly customized.
- **Server-side gates are respected, not bypassed**: Zen free-tier models refuse direct API calls by design ("can only be used in OpenCode"); free usage goes through providers whose free tiers are API-accessible (NIM, OpenRouter, Groq), same approach as free-claude-code's provider routing.
- **Live catalogue per provider**: `/model` lists whatever the active base URL serves.

### 4. Observability, Tracing, HITL Web Search & Session TODOs
- **LangSmith Tracing & Studio** (`src/agent/tracing.py`, `langgraph.json`): end-to-end thread/project tracing when `LANGSMITH_TRACING=true` and local graph visualization via `langgraph dev`.
- **Early Context Compaction**: triggers summarization at 50% of the context window (`MOTOR_SUMMARIZE_FRACTION=0.5`) to keep long optimization sessions fast and cheap.
- **Tavily Web Search**: General knowledge, IEEE standards, and technical benchmarks, guarded by thread-safe `/hitl` interactive approval.
- **Mid-Session TODO Tracking**: DeepAgents built-in `write_todos` renders a live status card above the CLI prompt.

---

## Project Folders

Each motor project is self-contained:

```
workspace/projects/<slug>/
├── spec.json       # targets, param bounds, constraints, locked list, operating point
├── ledger.jsonl    # scored CANDIDATE_RESULT log (append-only)
├── scratch/        # generated run scripts for this project
├── models/         # .mot files and backups (e.g. best_so_far.mot)
└── README.md       # project notes
```

Create/select on launch (`/project new <slug>`, `/project use <slug>`).
An example template ships under `workspace/specs/` for reference.

---

## Repository Layout

```
motor-deepagent/
├── apps/cli/           # Terminal UI: Rich renderer, prompt-toolkit REPL, slash commands
├── src/
│   ├── agent/          # DeepAgent factory, runtime, Windows path compat, LangSmith tracing
│   ├── motor/          # Machine-agnostic domain: spec, validate, scoring, ledger, sweep
│   ├── wiki/           # Paper/concept ingestion (ingest.py) & project memory (project_memory.py)
│   ├── tools/
│   │   ├── execution.py      # Guarded PyMotorCAD code execution (scan, mutex, budget, ledger)
│   │   ├── batch_tools.py    # Parallel batch validation, scoring, parameter RAG & wiki search
│   │   ├── files.py          # HITL-gated delete_file tool
│   │   ├── motor/            # validate_motor_params + score_motor_result
│   │   ├── search/           # Tavily web search (HITL-aware)
│   │   └── wiki/             # search_motorcad_parameters, wiki_tool, wiki_read_tool, ingest & memory tools
│   ├── parameter_search.py   # Local Motor-CAD parameter RAG (BGE-small-en-v1.5 / sqlite-vec)
│   ├── research/       # 3-node LangGraph research subgraph (LLM fallback enabled)
│   └── config/         # Settings, project resolver, provider model discovery, preflight checks
├── workspace/
│   ├── projects/<slug>/  # Canonical per-project spec, ledger, scratch/, models/
│   ├── specs/          # Example machine spec template (reference only)
│   ├── wiki/           # Living knowledge base: motor theory, PyMotorCAD docs, papers, concepts, project notes (workspace/wiki/projects/<slug>/ via record_project_note / recall_project_notes)
│   │   └── motorcad/parameter_database/  # 13 000+ indexed parameters (index in workspace/research_cache/)
│   ├── scratch/        # (gitignored) legacy per-session scripts
│   └── experiments/    # (gitignored) legacy per-project ledger data
├── tests/              # pytest suite: CLI, execution guards, motor domain, wiki, research
├── AGENTS.md           # General agent contract (project numbers live in project folders)
├── config.toml         # Runtime config (model, paths, HITL default)
├── langgraph.json      # LangGraph server config
└── pyproject.toml      # Package build & dependencies
```

---

## Tech Stack

| Layer | Libraries |
|---|---|
| Agent Runtime | [`deepagents`](https://github.com/langchain-ai/deepagents), [`langgraph`](https://github.com/langchain-ai/langgraph), [`langchain-core`](https://github.com/langchain-ai/langchain), [`langchain-openai`](https://github.com/langchain-ai/langchain), `langsmith` |
| Parameter RAG | `fastembed` (`BAAI/bge-small-en-v1.5`), `sqlite-vec`, `PyYAML` |
| Motor Simulation | [`ansys.motorcad.core`](https://motorcad.docs.pyansys.com/) (PyMotorCAD), `numpy` |
| Web Search | `tavily-python` |
| CLI & UI | `rich >= 13.0`, `prompt_toolkit >= 3.0` |
| Testing | `pytest`, `pytest-cov` |

---

## Installation & Configuration

### 1. Clone & Install
```bash
git clone https://github.com/UltraInstinct21/synrm-rotor-optimization-agent.git
cd synrm-rotor-optimization-agent

# Editable install with CLI entrypoint + local parameter RAG
uv sync --extra parameter-search
# or with pip:
pip install -e ".[parameter-search]"

# Motor-CAD integration (requires Ansys Motor-CAD licence)
pip install -e ".[motorcad]"
```

### 2. Configure Environment Variables
Copy `.env.example` -> `.env` and fill in your keys:

```env
# LLM provider (one-var switch: zen | openrouter | nim | groq)
OPENCODE_API_KEY=oc-...
LLM_PROVIDER=zen
LLM_MODEL=nemotron-3-ultra-free

# Tavily Web Search
TAVILY_API_KEY=tvly-your-tavily-key-here

# Active project folder + Motor-CAD
MOTOR_PROJECT=my_motor
MOTORCAD_EXE=C:\Ansys_Motor-CAD\2025_1_1\Motor-CAD_2025_1_1.exe

# Optional: scoring policy, context compaction & LangSmith tracing
MOTOR_AUTO_SCORE=1
MOTOR_SUMMARIZE_FRACTION=0.5
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_...
LANGSMITH_PROJECT=synrm-agent
```

### 3. Motor-CAD Requirement
Ansys Motor-CAD must be installed (`MOTORCAD_EXE`, default `C:\Ansys_Motor-CAD\2025_1_1\Motor-CAD_2025_1_1.exe`). The agent auto-launches it via PyMotorCAD when executing simulation scripts. `.mot` model files live in each project's `models/` folder and are never committed.

---

## Usage

### Launch the REPL
```bash
motor
```

### Slash Commands

| Command | Description |
|---|---|
| `/help` | Show all commands organized by category |
| `/todo` | Manage session TODO tasks (`list`, `add <task>`, `done <id>`, `clear`) |
| `/expanded` | Toggle expanded tool call details (inputs & outputs) |
| `/hitl [on/off]` | Toggle Human-In-The-Loop web search approval |
| `/model [id\|number\|prefix\|list\|refresh]` | List Opencode Zen models (auto-fetched live) or switch the active LLM model |
| `/project [list\|show\|new\|use]` | Manage project folders (each has its own spec/results/scripts) |
| `/spec [list\|show\|use]` | Manage machine specs (legacy view over project spec files) |
| `/score [on\|off]` | Toggle automatic post-solve scoring vs on-demand scoring |
| `/budget [reset]` | Show Motor-CAD solve budget and breaker state |
| `/config` | Display active agent and session configuration overview |
| `/key` / `/tavily` | Set or view API keys in-session |
| `/preflight` | Re-run startup environment checks |
| `/tools` | List all tools available to the agent |
| `/session` | Manage sessions (`list`, `new`, `load <id>`, `export [path]`) |
| `/history` | Show conversation message log for the active session |
| `/copy` | Copy the last assistant response to the clipboard |
| `/system` / `/version` | Display environment diagnostics or version info |
| `/clear` | Clear terminal screen |
| `/exit` | Save session and exit |

---

## Motor-CAD parameter search

Build (or rebuild) the local BGE-small-en-v1.5 / sqlite-vec index with these commands
from the repository root. FastEmbed runs it locally and SQLite with
sqlite-vec stores the vectors in `workspace/research_cache/`. Rebuild after editing
parameter sheets.

```bash
uv sync --extra parameter-search
uv run --extra parameter-search python -m src.parameter_search --build
uv run --extra parameter-search python -m src.parameter_search "torque at the shaft after drag losses" --limit 3
uv run --extra parameter-search python -m src.parameter_search ShaftTorque
```

The default parameter lookup route is the read-only parameter RAG tools:
`search_motorcad_parameters` (single lookup by exact name or engineering description)
and `search_motorcad_parameters_many` (batches of lookups). `wiki_tool(action="search",
scope="parameters", query="...", limit=3)` remains as a compatibility entry point and
returns the same records and source paths. Each hit includes the exact name, description,
units, input/output role, metadata, wiki page and original source.
Each parameter sheet produces one chunk with zero overlap. An exact name returns its
own record immediately. Descriptive queries return the nearest chunks by cosine distance.
Before generating a simulation script, verify that the selected parameter sheet
supports the requested role and units; a missing unit or unsupported match is
unresolved, and a non-empty vector match alone does not verify a variable.

## Running Tests

```bash
uv run --extra dev --extra parameter-search pytest tests/ -v
```

---

## License

[MIT](LICENSE)
