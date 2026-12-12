# motor-deepagent: End-to-End System Architecture, Design Decisions, and Engineering Deep Dive

---

## Executive Summary & System Mission

**`motor-deepagent`** is a production-grade, terminal-first autonomous AI engineering assistant purpose-built for electric motor design, multiphysics finite element analysis (FEA) automation, spec-driven optimization, and engineering research. Built on top of **LangChain DeepAgents**, **LangGraph**, **PyMotorCAD (`ansys.motorcad.core`)**, **Tavily**, **Rich**, and **Prompt Toolkit**, the system bridges the gap between high-level reasoning LLMs and deterministic, license-constrained engineering software.

```mermaid
flowchart TD
    USER([Engineer])

    subgraph CLI["Terminal CLI - apps/cli"]
        REPL["prompt_toolkit REPL and slash commands"]
        STREAM["Rich live token stream, Ctrl+O telemetry"]
        SESS["Session store and SqliteSaver checkpoints"]
    end

    subgraph ORCH["DeepAgent orchestrator - src/agent/factory.py"]
        REACT["ReAct loop and tool routing"]
        FSB["RobustFilesystemBackend"]
        EXPL["motor-explore read-only subagent"]
    end

    subgraph TOOLS["Registered tools"]
        EXEC["Execution engine: scan, mutex, budget, ledger"]
        DOMAIN["Domain engine: validate, score, sweep"]
        RESEARCH["LangGraph research subgraph"]
        WIKIT["wiki_tool and batch tools"]
        HITL["HITL gates: delete_file, tavily_search"]
    end

    subgraph DATA["Durable state"]
        PROJ[("Project folder: spec.json, ledger.jsonl, scratch, models")]
        WIKI[("Wiki: theory plus 13,004 parameter sheets")]
    end

    MC["Ansys Motor-CAD: single licensed instance"]
    LLM["LLM provider: zen, openrouter, nim, groq"]

    USER --> REPL
    REPL --> REACT
    REACT --> STREAM
    STREAM --> USER
    REACT <--> LLM
    REACT --> SESS
    REACT --> EXPL
    REACT --> EXEC
    REACT --> DOMAIN
    REACT --> RESEARCH
    REACT --> WIKIT
    REACT --> HITL
    EXEC --> MC
    EXEC --> PROJ
    DOMAIN --> PROJ
    WIKIT --> WIKI
    RESEARCH --> WIKI
```

### The Core Engineering Challenge
Electric machine design via FEA simulation introduces unique hurdles that break standard generative AI agents:
1. **Extremely Expensive Solves**: A single electromagnetic (EMag) finite-element calculation in Ansys Motor-CAD takes 45 to 90 seconds and locks a costly commercial license seat. Runaway trial-and-error loops rapidly exhaust compute budgets and licenses.
2. **Strict String-Exact Automation APIs**: Motor-CAD exposes thousands of internal automation variables (e.g., `ShaftTorque`, `PhaseAdvance`, `L1_Diameter`, `StatorCopperLossAC`). A single misspelled parameter does not raise a clear exception; it either silently fails, sets a default value, or throws an unhelpful COM/ActiveX error.
3. **Complex Geometric Invariants**: Motor rotors must respect physical constraints (e.g., inner barrier diameters cannot exceed outer barrier diameters, web thicknesses must exceed mechanical punching limits, barrier diameters cannot intersect the shaft or rotor OD). Submitting unvalidated geometry to an FEA solver results in mesh failures or wasted license time.
4. **Machine Generality**: The system must not be hardcoded to a single machine prototype. It must seamlessly handle Synchronous Reluctance Motors (SynRM), Permanent Magnet Synchronous Machines (PMSM/IPM), Brushless DC (BLDC), and Induction Motors across arbitrary power ratings without modifying codebase logic.

`motor-deepagent` solves these problems by combining a **spec-driven domain architecture**, **AST-based code safety scanning**, **single-instance mutex orchestration**, **two-tiered parameter search**, and a **two-phase optimization lifecycle**.

---

## Evolution & Design History: The "Why" Behind the Architecture

To understand why `motor-deepagent` is structured the way it is, one must examine its design evolution through the project's Architecture Decision Records (ADRs) and design plans located in `docs/superpowers/`:

```mermaid
timeline
    title Architecture evolution
    Phase 1 - Hybrid prototype (early 2026) : OpenAI Agents SDK plus LangGraph
                                            : 30+ custom tools, about 2500 lines
                                            : Keyword-routed StateGraph
    Phase 2 - DeepAgents migration (2026-07-08) : DeepAgents becomes the runtime
                                                : 18 redundant modules deleted
                                                : LangGraph kept only for research
    Phase 3 - Machine-general and hardened (current) : Per-project folders with spec.json
                                                     : Safety scan, mutex, budget, breaker
                                                     : Append-only scored ledger
```

### 1. The Redundant Tool Trap and the DeepAgents Migration
Early iterations accumulated over 30 custom tool wrappers across `src/tools/filesys/`, `src/tools/shell/`, `src/tools/memory/`, and `src/tools/execution/`. The codebase mixed OpenAI Agents SDK and LangGraph, suffered from two competing architectures (a rigid StateGraph router vs. an unstructured ReAct agent), and suffered from synchronization overhead.

On **2026-07-08**, the team approved the **Deep Agents Migration**:
- **Consolidated Runtime**: Adopted `deepagents` as the primary ReAct agent runtime. This allowed deleting ~2,500 lines of redundant file/directory management, memory storage, and shell wrappers, relying instead on built-in primitives (`read_file`, `write_file`, `edit_file`, `grep`, `ls`, `glob`, `write_todos`).
- **Targeted Subsystem Isolation**: Motor-CAD domain operations were repackaged as clean LangChain tools (`@tool`), while the multi-step research pipeline was isolated inside a dedicated LangGraph subgraph.

### 2. Why LangGraph for Research, but DeepAgents for Orchestration?
A key architectural question was: *Why not use LangGraph for everything, or DeepAgents for everything?*
- **The Orchestration Layer requires ReAct flexibility**: Motor design is dynamic. An engineer might ask to inspect parameters, check a spec, patch a script, run a simulation, or ask a theoretical question. A fixed LangGraph state machine with rigid edges (`classify` $\rightarrow$ `route` $\rightarrow$ `execute` $\rightarrow$ `synthesize`) was too brittle, requiring constant conditional edge gymnastics. DeepAgents' ReAct loop allows natural tool selection and iterative problem-solving.
- **The Research Pipeline requires strict DAG determinism**: Reviewing technical literature and synthesizing multi-document findings is not an open-ended loop; it is an acyclic pipeline (`normalize_question` $\rightarrow$ `collect_context` $\rightarrow$ `synthesize_research_report`). LangGraph provides deterministic state tracking, token budget management, and schema-enforced output extraction.
- **Latency Optimization**: Originally, the research subgraph executed 5 sequential LLM calls (normalize, collect, source selection, claim extraction, synthesis). This was refactored into a **3-node, 2-LLM-call pipeline** using LangGraph's `@entrypoint` functional API, cutting query latency by 60% and drastically reducing API rate-limit exhaustion.

### 3. Transition from Hardcoded Machine Scripts to Active Project Folders
Early versions contained hardcoded scripts like `optimize_synrm_v4.py` and assumed a 45 kW SynRM machine. This violated engineering separation of concerns. The architecture was refactored so that **all project numbers live exclusively in self-contained project folders**:
```
workspace/projects/<slug>/
├── spec.json       # Targets, bounds, constraints, locked params, operating point
├── ledger.jsonl    # Append-only experiment ledger with auto-scored evaluations
├── scratch/        # Auto-generated simulation scripts for this project
├── models/         # Motor-CAD .mot files and backups (e.g. best_so_far.mot)
└── README.md       # Project engineering notes
```
The agent discovers the active project dynamically (`$MOTOR_PROJECT` $\rightarrow$ `workspace/projects/active.json` $\rightarrow$ legacy fallback) and treats `spec.json` as the immutable source of truth.

---

## Detailed Repository & Module Layout

```
motor-deepagent/
├── apps/
│   └── cli/                        # Interactive terminal harness
│       ├── app.py                  # MotorCLI main loop, dynamic prompt & toolbar
│       ├── commands.py             # Slash command registry (/project, /model, /budget, etc.)
│       ├── display.py              # Rich rendering cards, error panels, HITL dialogs
│       ├── main.py                 # CLI entrypoint & checkpointer initialization
│       ├── project_wizard.py       # Interactive project selection/creation wizard
│       ├── session.py              # File-backed session history & TODO store
│       ├── streaming.py            # Live token streaming, key listeners (Ctrl+O), interrupts
│       └── theme.py                # ANSI colors, theme definitions, diagnostic banners
├── src/
│   ├── agent/                      # Core agent runtime & orchestration
│   │   ├── factory.py              # build_agent(), system prompts, explorer subagent
│   │   └── runtime.py              # run_request() backward-compat headless entrypoint
│   ├── artifacts/                  # Pydantic data exchange schemas
│   │   └── research_report.py      # Structured research schemas & contracts
│   ├── config/                     # Settings & environment lifecycle
│   │   ├── preflight.py            # Diagnostic preflight verification checks
│   │   ├── projects.py             # Per-project folder management & resolution logic
│   │   └── settings.py             # Provider profiles (Zen, NIM, Groq, OpenRouter), LLM client
│   ├── motor/                      # Machine-agnostic domain engine
│   │   ├── ledger.py               # JSONL experiment ledger & best-result extraction
│   │   ├── scoring.py              # Objective function calculation & metric derivation
│   │   ├── spec.py                 # MachineSpec schema loader & constraint parser
│   │   ├── sweep.py                # Seeded Latin Hypercube & coordinate descent samplers
│   │   └── validate.py             # Pre-solve geometric & invariant boundary validator
│   ├── research/                   # LangGraph research pipeline
│   │   ├── graph.py                # @entrypoint functional research pipeline
│   │   ├── schemas.py              # Pydantic models for normalization & synthesis
│   │   ├── state.py                # ResearchState TypedDict
│   │   ├── nodes/                  # Pipeline stages (normalize, collect, synthesize)
│   │   └── prompts/                # Focused system prompts for research tasks
│   └── tools/                      # Registered LangChain tools
│       ├── batch_tools.py          # Parallel-safe batch_validate_params & wiki_search_many
│       ├── execution.py            # Guarded PyMotorCAD code execution, mutex, safety scan
│       ├── files.py                # HITL-gated delete_file tool
│       ├── motor/                  # validate_motor_params & score_motor_result tools
│       ├── research/               # research_subgraph tool wrapper
│       ├── search/                 # tavily_search tool with HITL approval
│       └── wiki/                   # wiki_tool (two-tier parameter database engine)
├── workspace/
│   ├── projects/                   # Canonical user projects (37kw, bldc, synrm_45kw)
│   ├── specs/                      # Example machine spec template (reference only)
│   └── wiki/                       # Living engineering documentation
│       ├── concepts/               # Motor theory (DQ, MTPA, flux barriers, saliency)
│       ├── design_guidelines/      # Practical engineering rules (bridges, airgap, stack)
│       ├── equations/              # Analytical motor sizing & loss formulations
│       └── motorcad/               # PyMotorCAD API guides & 13,004 parameter database
├── AGENTS.md                       # Machine-general agent contract & anti-hallucination rules
├── CLAUDE.md                       # Developer & maintenance guidelines
├── config.toml                     # DeepAgents runtime configuration
├── langgraph.json                  # LangGraph server configuration
└── pyproject.toml                  # Python package configuration (Python >= 3.13)
```

---

## Subsystem Architecture End-to-End

### 1. Terminal CLI & User Experience Layer (`apps/cli/`)

The terminal user interface is engineered with `prompt_toolkit` and `rich` to provide an interactive IDE-like engineering experience without terminal flicker or stdout collision.

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│ [PREFLIGHT] Environment                                                     │
│ Check            Status   Details                                           │
│ LLM provider       OK     zen via https://opencode.ai/zen/v1                │
│ Active project     OK     synrm_45kw at D:\SRM\Agent\workspace\projects\... │
│ Motor-CAD          OK     C:\Ansys_Motor-CAD\2025_1_1\Motor-CAD_2025_1_1.exe│
└─────────────────────────────────────────────────────────────────────────────┘
  motor [sess_4f82] > optimize flux barrier 1 web thickness
  
  -- Running [validate_motor_params]... (42ms)
  -- Running [create_run_file] -> sim_89a1.py (12ms)
  -- Running [execute_run_file] -> Exit Code 0 (58.4s)
  
  [ASSISTANT RESPONSE - STREAMING MARKDOWN]
  The candidate geometry was validated and simulated in Motor-CAD:
  - Torque: 144.2 Nm (Target: 143.0 Nm ± 2%) -> PASSED
  - Efficiency: 96.4% (Min: 96.0%) -> PASSED
  Objective score improved from 2.14 to 0.82.
┌─────────────────────────────────────────────────────────────────────────────┐
│ Model: nemotron-3-ultra-free | Session: sess_4f82 (6 msgs) | Logs (Ctrl+O): ON│
│ motor [sess_4f82] > [Executing... press Ctrl+C to cancel]                   │
└─────────────────────────────────────────────────────────────────────────────┘
```

```mermaid
sequenceDiagram
    actor U as Engineer
    participant C as CLI
    participant A as DeepAgent
    participant L as LLM
    participant T as Tools
    participant K as SqliteSaver

    U->>C: prompt
    C->>K: load thread_id state
    C->>A: stream request
    loop ReAct until final answer
        A->>L: messages plus tool schemas
        L-->>A: tokens and tool calls
        A-->>C: on_chat_model_stream chunks
        A->>T: tool call
        T-->>A: tool result
        A-->>C: tool card, duration
    end
    A->>K: checkpoint turn
    C-->>U: rendered markdown
    Note over U,C: Ctrl+C cancels, partial tokens are saved as interrupted
    Note over U,C: Ctrl+O toggles expanded tool telemetry live
```


#### Key Engineering Features in CLI:
- **Glitch-Free Dynamic Redraw (`streaming.py`)**: Token streaming uses `rich.live.Live` with a custom bottom input bar (`render_bottom_input_bar`). Text chunks from `on_chat_model_stream` render incrementally without clearing or redrawing the entire screen history.
- **Mid-Execution Telemetry Toggle (`Ctrl+O`)**: Using an asynchronous non-blocking keyboard listener (`_listen_keys` via `msvcrt.kbhit` on Windows or `select` on POSIX), the user can press `Ctrl+O` *while the model is generating or a simulation is running* to instantly toggle between compact mode and expanded telemetry (showing full tool arguments, outputs, and exact millisecond durations).
- **Non-Destructive Interrupts (`Ctrl+C`)**: When an engineer cancels a long solve with `Ctrl+C`, the CLI catches `asyncio.CancelledError`, extracts any partial tokens received so far, tags the message with `[Response interrupted by user]`, and commits it to the session store. The conversation state and checkpointer remain fully intact for the next prompt.
- **Persistent State Checkpointing**: Employs `SqliteSaver` pointing to `.session/checkpoints.db` (with an `InMemorySaver` fallback). Turns are tied to a persistent `session.id` (`thread_id`), ensuring the agent does not suffer from amnesia or re-run expensive wiki parameter lookups across prompts.
- **Preflight Diagnostics (`src/config/preflight.py`)**: Runs before Turn 1 to verify the LLM API key, model catalogue availability, active project folder validity, `.mot` reference model presence, Motor-CAD executable existence, and workspace write permissions. Failures are highlighted immediately.

---

### 2. Multi-Provider LLM & Entitlement Resiliency Layer (`src/config/`)

Commercial LLM deployments in engineering environments face API rate limits, model deprecations, and entitlement barriers. The config system (`src/config/settings.py`) provides an intelligent client layer.

#### Direct Static-Key Provider Routing
The system operates as a direct client using static Bearer keys. It strictly avoids brittle session/OAuth flows or client spoofing. A single environment switch (`LLM_PROVIDER`) configures base URLs, key environment variables, header requirements, and model catalogue paths:

| Provider Slug | Target Base URL | Key Environment Variable | Default Model | Fallback Models |
|---|---|---|---|---|
| `zen` | `https://opencode.ai/zen/v1` | `OPENCODE_API_KEY` | `nemotron-3-ultra-free` | `nemotron-3.5-lightning-free`, `mimo-v2.5-free`, `deepseek-v4-flash-free` |
| `openrouter` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `openrouter/free` | `openrouter/free` |
| `nim` | `https://integrate.api.nvidia.com/v1`| `NVIDIA_NIM_API_KEY` | `nvidia/nemotron-3-super-120b-a12b`| `deepseek-ai/deepseek-v4-flash-0731` |
| `groq` | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | `llama-3.3-70b-versatile` | `llama-3.3-70b-versatile` |

#### Dynamic Model Discovery with TTL Caching
Rather than hardcoding model IDs, `fetch_zen_models()` queries the OpenAI-compatible `/models` endpoint, caches the result in-memory with a configurable TTL (`ZEN_MODELS_TTL_SECONDS=3600`), and gracefully falls back to a curated offline list (`_FALLBACK_ZEN_MODELS`) if the network is down. The `/model` command allows live switching by ID, list index, or fuzzy prefix matching.

#### Resilient Fallback Invocation (`invoke_with_fallback`)
When calling auxiliary models (such as the research subgraph), transient outages or rate limits trigger `invoke_with_fallback()`. It iterates through the provider's fallback model ladder before propagating an exception, guaranteeing high uptime during automated sweeps.


```mermaid
flowchart TD
    ENV["LLM_PROVIDER env var"] --> PROF["Provider profile: base URL, key var, defaults"]
    PROF --> CAT{"Model catalogue cached and fresh?"}
    CAT -- yes --> USE["Use cached /models list"]
    CAT -- no --> FETCH["GET /models"]
    FETCH -- ok --> STORE["Cache with TTL 3600 s"]
    FETCH -- network down --> OFF["Curated offline fallback list"]
    STORE --> USE
    OFF --> USE
    USE --> CALL["Invoke chosen model"]
    CALL -- success --> DONE([Response])
    CALL -- rate limit or outage --> NEXT{"More fallback models?"}
    NEXT -- yes --> CALL2["Try next model in ladder"]
    CALL2 --> CALL
    NEXT -- no --> FAIL([Raise to caller])
```

#### Context Window Awareness
`get_llm()` explicitly attaches `llm.profile = {"max_input_tokens": 65536}` to the `ChatOpenAI` instance. Without this, LangChain DeepAgents' internal `SummarizationMiddleware` assumes a 170,000-token context window by default, which causes hard context-overflow errors on smaller, faster models.

---

### 3. Agent Orchestrator & Safety Harness (`src/agent/factory.py`)

The agent factory builds the unified DeepAgents instance, establishes the system contract, and configures tool harnesses.

#### Eliminating Dangerous Auto-Injected Primitives
By default, LangChain DeepAgents automatically injects a `general-purpose` subagent equipped with a `task` tool, along with a default `execute` shell tool. In an engineering environment driving a desktop CAD simulator, this introduced two severe vulnerabilities:
1. The auto-injected subagent inherited *all* parent tools (including Motor-CAD script execution) but *did not inherit* the safety system prompt, creating a vector for unvalidated, unbudgeted solves.
2. The default `execute` tool expected a `SandboxBackendProtocol`. On a local filesystem backend, calling it resulted in hard exceptions.

To eliminate this, `factory.py` uses `register_harness_profile`:
```python
register_harness_profile(
    "openai",
    HarnessProfile(
        general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
        excluded_tools=frozenset({"execute"}),
    ),
)
```

#### Windows Filesystem Normalization (`RobustFilesystemBackend`)
Windows absolute paths (e.g., `D:\SRM\Agent\workspace\scratch\run.py`) frequently break Linux-centric agent frameworks that expect POSIX paths starting with `/`. `factory.py` implements `RobustFilesystemBackend`, which intercepts path queries and safely converts Windows absolute paths into workspace-relative virtual keys.

#### The `motor-explore` Read-Only Subagent
To allow deep exploration of the parameter database and codebase without risking expensive Motor-CAD license checkouts, `factory.py` configures a dedicated subagent named `motor-explore`. Its safety is enforced **by structural tool omission** rather than prompt instructions alone:
- **Equipped Tools**: `wiki_tool`, `research_subgraph`, `validate_motor_params`, `score_motor_result`, and read-only filesystem operations (`ls`, `read_file`, `glob`, `grep`).
- **Omitted Tools**: No `create_run_file`, no `execute_run_file`, no `execute_generated_motorcad_code`, no `delete_file`, and no web search. It is physically impossible for this subagent to trigger a Motor-CAD solve or delete a file.


```mermaid
flowchart LR
    subgraph MAIN["Main agent"]
        M1["create_run_file / execute_run_file"]
        M2["execute_generated_motorcad_code"]
        M3["edit_file / write_file"]
        M4["delete_file (HITL)"]
        M5["tavily_search (HITL)"]
    end

    subgraph SHARED["Both agents"]
        S1["wiki_tool, wiki_search_many"]
        S2["research_subgraph"]
        S3["validate_motor_params, score_motor_result"]
        S4["ls, read_file, glob, grep"]
    end

    subgraph EXPLORE["motor-explore subagent"]
        E1["No solver access"]
        E2["No writes or deletes"]
        E3["No web search"]
    end

    MAIN --- SHARED
    SHARED --- EXPLORE
```

#### The Tool Discipline: Parallel Reads vs. Serial Writes
The system prompt strictly enforces an execution taxonomy:
- **Parallel-Safe (Batch up to 3–5 per turn in ONE message)**: `validate_motor_params`, `score_motor_result`, `batch_validate_params`, `wiki_tool(action='search')`, `wiki_search_many`, `read_file`, `glob`, `grep`.
- **Serial-Only (Strictly 1 per turn, sequential)**: `create_run_file`, `execute_run_file`, `execute_generated_motorcad_code`, `edit_file`, `delete_file`. Motor-CAD is single-instance; overlapping calls are blocked by mutex.

---

### 4. PyMotorCAD Execution Engine & Sandbox Guardrails (`src/tools/execution.py`)

Simulation execution is the most critical and hazardous component in the architecture. `execution.py` provides multi-layered defenses.

```mermaid
flowchart TD
    IN["Generated Python from LLM"] --> S1{"1. Safety scan: strip strings and comments, regex denylist"}
    S1 -- findings --> B1(["BLOCKED: safety error"])
    S1 -- clean --> S2{"2. Path boundary: writes only to project scratch and models"}
    S2 -- violation --> B2(["BLOCKED: path error"])
    S2 -- ok --> S3{"3. Budget and breaker check"}
    S3 -- breaker tripped --> B3(["BLOCKED: reset with /budget reset"])
    S3 -- budget exhausted --> B4(["BLOCKED: raise MOTORCAD_MAX_SOLVES"])
    S3 -- ok --> S4{"4. Acquire _EXEC_LOCK, poll up to 30 s"}
    S4 -- still locked --> B5(["status busy, retry_after_s 5"])
    S4 -- acquired --> S5["5. Run subprocess, timeout clamped 60 to 3600 s"]
    S5 --> OUT["Capture stdout and stderr, head and tail truncation"]
    OUT --> HOOK["Ledger hook: parse CANDIDATE_RESULT lines"]
    HOOK --> REC["Record success or failure for breaker"]
    REC --> RET(["Tool result with script_path and ledger metadata"])
```

#### Layer 1: Static AST & Tokenized Safety Scan (`scan_code_safety`)
Before any generated Python script is written or executed, it passes through `scan_code_safety()`.
- **Comment and String Stripping (`_strip_strings_and_comments`)**: The code is tokenized using Python's built-in `tokenize` module. String literals and comments are stripped out. This ensures that:
  1. Benign comments mentioning banned words (e.g. `# Note: do not use os.system`) are not falsely flagged.
  2. Malicious code attempting to hide banned calls inside strings or comments cannot bypass the scanner.
- **Banned Primitives**: Rejects any code matching:
  - Destructive filesystem operations: `shutil.rmtree`, `shutil.remove`, `os.remove`, `os.unlink`, `os.rmdir`, `os.rename`.
  - Process spawning: `subprocess`, `os.system`, `os.popen`, `os.spawn*`, `os.exec*`.
  - Network and exfiltration: `socket`, `urllib`, `requests`, `http.client`, `ftplib`.
  - Dynamic code execution: `eval(`, `exec(`, `__import__(`, `importlib`.

#### Layer 2: Single-Instance Mutex Lock (`_EXEC_LOCK`)
Motor-CAD operates as a single desktop process listening on ActiveX/COM. If two threads or processes attempt to communicate with Motor-CAD simultaneously, the COM pipe deadlocks or corrupts memory.
`execution.py` enforces a global process lock `_EXEC_LOCK`. If a second tool call arrives while a solve is running, the caller enters a queued polling loop (`_EXEC_WAIT_TIMEOUT_S = 30`). If the lock is still held after 30 seconds, it returns a structured JSON payload:
```json
{
  "status": "busy",
  "code": "busy_retry",
  "retry_after_s": 5,
  "hint": "wait then retry; do not parallelize execution tools"
}
```
The agent reads this status, pauses, and retries in the next turn without crashing.

#### Layer 3: Solve Budget & Circuit Breaker
- **Solve Budget**: Each script that invokes `mc.do_magnetic_calculation()` consumes one unit from a per-session budget (`$MOTORCAD_MAX_SOLVES`, default 200). When the budget hits zero, further solves are blocked, prompting the user to review results or raise the cap (`/budget reset`). Inspection scripts that only read geometry or parameters do not consume solve budget.
- **Circuit Breaker**: If 8 consecutive executions fail (due to syntax errors, license disconnects, or invalid parameters), the circuit breaker trips. It halts further execution until the user inspects stderr and manually resets the breaker (`/budget reset`), preventing infinite failure loops from draining tokens or licenses.


```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Closed: execution succeeds, failures reset to 0
    Closed --> Closed: execution fails, failures + 1
    Closed --> Open: consecutive failures reach 8
    Open --> Closed: user runs /budget reset
    Closed --> Exhausted: solves used reach MOTORCAD_MAX_SOLVES
    Exhausted --> Closed: /budget reset or higher cap
    note right of Open
        All execution is blocked
        until the root cause is fixed
    end note
    note right of Exhausted
        Only solving is blocked
        inspection scripts still run
    end note
```

#### Layer 4: The Persist-and-Patch Script Lifecycle
In naive coding agents, if a generated script fails, the agent generates a completely new script from scratch on the next turn, often forgetting previous fixes. `motor-deepagent` implements a **persist-and-patch** model:
1. Scripts created via `create_run_file` or `execute_generated_motorcad_code` are **never deleted upon failure**. They remain in the active project's `scratch/` directory.
2. The execution outcome returns the absolute `script_path`.
3. If an execution fails, the agent is instructed to use `edit_file` to patch the specific broken lines and re-run using `execute_run_file(filename)`. This dramatically saves tokens and converges faster.

#### Layer 5: Automated Experiment Ledger Hook (`_ledger_hook`)
When a simulation finishes, the execution wrapper inspects `stdout` using regex `^CANDIDATE_RESULT:\s*(\{.*\})\s*$`. If present:
1. It parses the candidate parameters and raw simulation metrics.
2. It immediately evaluates the candidate against the active `spec.json` using `score_candidate()`.
3. It appends the scored record to `workspace/projects/<slug>/ledger.jsonl`.
4. It enriches the tool output with ledger metadata:
```json
{
  "status": "success",
  "ledger": {
    "logged": 1,
    "project": "45kW SynRM rotor optimization",
    "ledger_path": "D:/SRM/Agent/workspace/projects/synrm_45kw/ledger.jsonl",
    "best_objective_this_run": 0.824
  }
}
```

```mermaid
sequenceDiagram
    participant G as Generated script
    participant X as execution.py
    participant S as scoring.py
    participant SP as spec.json
    participant LG as ledger.jsonl

    G->>X: stdout with CANDIDATE_RESULT json lines
    X->>X: regex match each line
    X->>SP: load active spec
    X->>S: score_candidate(results, spec)
    S->>S: derive shaft power and efficiency
    S-->>X: objective, checks, all_passed
    X->>LG: append scored record
    X-->>G: success plus ledger summary and best_objective_this_run
```


---

### 5. Machine-Agnostic Domain Engine (`src/motor/`)

The motor domain engine decouples simulation physics from agent logic. It consists of five foundational modules:

```mermaid
flowchart TD
    subgraph SPEC["MachineSpec - spec.json"]
        OP["operating_point"]
        TG["targets: target, tol_pct, min"]
        PR["params: min, max, baseline, unit"]
        OC["order_chains: L1 less than L2 less than L3"]
        MM["minimums and maximums"]
        LK["locked parameters"]
    end

    CAND["Candidate params"] --> VAL
    PR --> VAL
    OC --> VAL
    MM --> VAL
    LK --> VAL

    VAL{"validate_parameters"}
    VAL -- errors --> SKIP(["Skip solve: 0 s licence time"])
    VAL -- ok --> SOLVE["Motor-CAD solve"]

    SOLVE --> RES["Raw results: torque, input power, speed"]
    RES --> SC["score_candidate"]
    OP --> SC
    TG --> SC
    SC --> OBJ["objective, per-target checks, all_passed"]
    OBJ --> LEDGER[("ledger.jsonl")]
    LEDGER --> BEST["best_by_objective"]
    BEST --> SWEEP["sweep: latin_hypercube, neighbors, has_converged"]
    SWEEP --> CAND
```

#### Spec Schema & Constraints (`spec.py`)
A motor specification defines the optimization envelope:
- **`operating_point`**: Speed (RPM), control angle (PhaseAdvance), cycles, and calculation options. Never hardcoded in Python.
- **`targets`**: Desired performance metrics. Supports tolerance targets (`target` $\pm$ `tol_pct`) and threshold constraints (`min`).
- **`params`**: Variables permitted to vary, along with upper and lower bounds.
- **`order_chains`**: Enforces relational geometric constraints. For example, in a 3-barrier rotor:
  $$\text{L1\_Diameter} < \text{L2\_Diameter} < \text{L3\_Diameter}$$
- **`minimums` and `maximums`**: Hard mechanical barriers (e.g., minimum bridge thickness $\ge 1.0\text{ mm}$ to prevent centrifugal rupture).
- **`locked`**: Parameters that must remain constant (e.g., stator dimensions, airgap, shaft diameter, lamination stack).

#### Pre-Solve Validation (`validate.py`)
The tool `validate_motor_params` executes `validate_parameters()`:
- Evaluates candidate parameters in less than **1 millisecond**.
- Catches ordering violations, locked parameter mutations, and out-of-bounds inputs.
- Prevents 90-second solver aborts, saving license time and preventing corrupted Motor-CAD geometries.

#### Deterministic Scoring (`scoring.py`)
The tool `score_motor_result` calculates objective compliance:
1. **Metric Derivation**: Derives mechanical shaft power and efficiency from raw electrical outputs:
   $$P_{\text{shaft}} = \tau \cdot \omega = \tau \cdot \left(\frac{2\pi \cdot \text{RPM}}{60}\right)$$
   $$\eta = \frac{P_{\text{shaft}}}{P_{\text{input}}} \times 100\%$$
2. **Objective Formulation**: A scalar objective where **lower is better** (0.0 represents a perfect design meeting all targets with zero error):
   - For tolerance targets:
     $$\text{Penalty} = \frac{|\text{Actual} - \text{Target}|}{|\text{Target}|} \times 100$$
   - For minimum threshold targets:
     $$\text{Penalty} = 2.0 \times \left(\frac{\text{Min} - \text{Actual}}{|\text{Min}|} \times 100\right) \quad (\text{if Actual} < \text{Min})$$
   - Minimum violations hurt double ($2.0\times$), ensuring the optimizer prioritizes legal efficiency and power factor thresholds over marginal torque gains.

#### Seeded Sweeps (`sweep.py`)
Provides deterministic sampling routines:
- **`latin_hypercube(bounds, n, seed)`**: Stratified Latin Hypercube sampling over bounded hypervolumes. Using an explicit seed ensures that Phase 1 exploration is 100% reproducible across runs.
- **`neighbors(candidate, steps)`**: Coordinate descent generator ($2 \times N$ candidates perturbing each parameter by $\pm \text{step}$).
- **`has_converged(torque_history, tol)`**: Convergence detector evaluating variance over sliding windows.

---

### 6. The LLM Wiki & 13,000+ Parameter Database (`workspace/wiki/`)

The wiki is the system's **durable engineering brain**: a file-backed, Obsidian-style
Markdown knowledge graph that the LLM reads at runtime instead of relying on model
memory. It has two distinct layers with different trust levels:

```mermaid
flowchart TD
    RAW[("raw/ActiveXParameters.xlsx - immutable source of truth")]
    ING["One-time ingestion: one Markdown file per row"]
    WIKI[("Compiled wiki - LLM-readable, link-navigable")]
    TOOL["wiki_tool search and read, research collect_context"]
    LLM["LLM reasoning and generated PyMotorCAD scripts"]
    RAW --> ING
    ING --> WIKI
    WIKI --> TOOL
    TOOL --> LLM
    LLM -. "every get or set name must resolve here first" .-> WIKI
```

**Layer 1 — Raw sources (`workspace/wiki/raw/`)** are immutable. Currently this is
`ActiveXParameters.xlsx` (the Motor-CAD ActiveX automation export: 13,005 rows).
The agent may read/parse/summarize raw files but must **never modify** them. Every
compiled page records its `source_file` in frontmatter (e.g.
`source_file: D:/SRM/Agent/workspace/wiki/raw/ActiveXParameters.xlsx`) so any claim
is traceable to provenance. This is enforced by the evidence policy in
`workspace/AGENTS.md` (§6): unknown variable names, API signatures, equations, and
workflow steps must be marked `Unverified`/`Hypothesis`, never presented as fact.

**Layer 2 — Compiled wiki (`workspace/wiki/`)** is AI-maintained Markdown the agent
searches *before* re-reading raw sources. Path root is `src/config/settings.py`:
`WIKI_ROOT = WORKSPACE_ROOT / "wiki"`, so all tool paths are workspace-relative and
portable across machines.

#### 6.1 Physical layout on disk — how files are stored and categorised

```text
workspace/wiki/
├── index.md                        # Top-level nav hub (core pages, architecture, Motor-CAD links)
├── codebase_map.md / project_overview.md / known_issues.md / active_tasks.md / log.md
├── concepts/            (6 pages)  # Machine theory: dq-theory, mtpa-control, saliency-ratio,
│                                   #   flux-barriers, ... — WHAT a concept is + why it matters
├── design_guidelines/   (5 pages)  # Practical rules: rotor-barrier-design, rotor-bridge-design,
│                                   #   airgap-guidelines, ... — typical ranges, tradeoffs, failure modes
├── equations/           (5 pages)  # Analytical forms: torque-equation, power-factor-equation,
│                                   #   sizing-equation, ... — statement + symbols + units + assumptions
├── topologies/          (4 pages)  # synrm, pmasynrm, ipmsm, ... — principle, variables, pros/cons
├── papers/ / raw/ / .obsidian/     # Research notes, immutable ingestion sources, graph cache
└── motorcad/            (55 guides + parameter_database/)
    ├── index.md                    # KB hub: links parameter DB, workflows, API guides
    ├── workflow.md / parameters.md / result_fields.md   # Hand-curated EMag/thermal sequences,
    │                               #   common input names, common output names (pre-verified, no search needed)
    ├── pymotorcad-*.md  (~48 files)# Per-topic API guides: getting-started, calculations-api,
    │                               #   geometry-basic/drawing/shapes/tree, adaptive-geometry,
    │                               #   curved-flux-barriers, bezier-rotor-pockets, lab-api,
    │                               #   thermal steady-state/transient, graphs-api, force-extraction,
    │                               #   stress-postprocessing, errors, troubleshooting, ...
    └── parameter_database/         # Machine-generated, exhaustive automation reference
        ├── index.md                # Master index: counts + 140-row category table + report links
        ├── categories/  (140 .md)  # ONE sheet per subsystem (see §6.4) — the search index
        ├── parameters/  (~13k .md) # ONE sheet per automation variable (see §6.3) — the detail store
        ├── data_types/  (9 .md)    # ONE sheet per COM data type (see §6.5)
        └── reports/     (3 .md)    # coverage.md, duplicates.md, missing_descriptions.md audits
```

Categorisation principle: **curated theory** (`concepts/`, `equations/`,
`design_guidelines/`, `topologies/`, `pymotorcad-*.md`) is small, hand-written, and
fully scanned on every query; **exhaustive reference** (`parameters/`, ~64 MB raw
text) is machine-generated and *excluded* from scans by default — its much smaller
`categories/` summaries act as the index. `collect_context.py` and `wiki_tool.py`
both enforce this with the same skip set (`_SKIP_DIRS = {"parameters"}`).

#### 6.2 How the parameter database is built (ingestion)

1. **Source**: `ActiveXParameters.xlsx` → 13,005 CSV rows processed.
2. **Dedup**: 1 duplicate name resolved (see `reports/duplicates.md`) → **13,004 unique
   parameters** (on-disk count may read ~12,998 if filenames collide after
   sanitising characters such as `(`, `)`, spaces — e.g. `Axle_Dia_(F)`).
3. **Partition into 140 categories** mirroring Motor-CAD's internal grouping
   (`reports/coverage.md` has the full histogram). Heavy hitters:
   `Magnetics` (1,468), `EWdg_Spray_Cooling` (1,419), `Through_Vent` (1,124),
   `End_Space` (812), `Calc_Options` (695), `Water_Jacket_Data` (556),
   `Dimensions` (510), `TVent_Data` (418). Small but LLM-critical categories:
   `Airgap` (28), `Mechanical` (77), `FEA_Settings` (107), `Winding` (106).
4. **Emit one Markdown file per parameter** into `parameters/<ExactName>.md`
   (filename preserves Motor-CAD's exact case-sensitive automation string), one per
   category into `categories/<Category>.md`, one per COM type into
   `data_types/<type>.md`, plus the master `index.md` table and audit reports.

#### 6.3 Per-parameter file anatomy — how one variable is stored

Every `parameters/<Name>.md` follows an identical schema (example:
`parameters/ShaftTorque.md`, `parameters/PhaseAdvance.md`):

```markdown
---
type: motorcad_parameter
parameter_name: ShaftTorque        # exact automation string for mc.get/set_variable
category: Magnetics                # subsystem bucket (links to categories/Magnetics.md)
input_output: o/p                  # i/p = settable input, o/p = read-only result,
                                   # compatibility = legacy/derived shim
data_type: double                  # COM type (links to data_types/double.md)
units: Nm                          # physical units (5,314 params have no units: N/A)
default_value: '0'
source_file: .../raw/ActiveXParameters.xlsx
aliases: [ShaftTorque, Shaft Torque, shaft_torque, ...]  # case/spacing variants for search recall
related_parameters: [[.../NumLoadPoints|...], ...]       # ~10 same-subsystem neighbours
related_workflows: [] / related_concepts: []             # curated cross-links (often empty, fillable)
confidence: Verified
---
# ShaftTorque
## Summary / ## Description        # one-line semantics ("Torque at shaft ... taking into account drag losses")
## Metadata                        # i/p-o/p, category link, units, default, data-type link
## Search Keywords                 # token list (name variants + category + type + description words)
## Related Parameters              # same 10 neighbours as frontmatter, as clickable [[links]]
## Related Wiki Pages              # theory bridges, e.g. [[equations/torque-equation]], [[concepts/torque-ripple]]
## Source                          # original CSV/Excel path
```

Key encodings the LLM depends on: `input_output` tells it whether
`mc.set_variable("PhaseAdvance", …)` is legal (`i/p`, units `EDeg`) versus
`mc.get_variable("ShaftTorque")` being read-only (`o/p`, units `Nm`);
`data_type` tells it what Python value to pass (`double` → float, `integer` →
int, `boolean` → bool, `OleStr`/`String` → str, plus `double 1d/2d Array` for
load-point tables); `default_value` gives the reset baseline; `aliases` +
`Search Keywords` give the fuzzy-search recall surface.

#### 6.4 Category sheets — the search index

Each `categories/<Category>.md` (e.g. `Dimensions.md`, 510 rows) has frontmatter
(`type: motorcad_parameter_category, category_name, parameter_count, source_file`)
plus a single Markdown table:

```markdown
| Parameter Name | Input/Output | Data Type | Units | Description |
| [[.../parameters/Airgap|Airgap]] | i/p | double | mm | Airgap - including ... |
| [[.../parameters/Area_Slot|Area_Slot]] | o/p | double | mm² | Slot area - ... |
```

Because every parameter name appears verbatim in exactly one category table, a
keyword scan over just the 140 category files (a few MB) *names* any variable
without touching the 13k detail files (~64 MB). This is why both search paths
treat category sheets as the index and detail sheets as fetch-on-demand.

#### 6.5 Master index, data-type sheets, audit reports — how they connect

- **`parameter_database/index.md`**: frontmatter counts (`parameter_count: 13004,
  category_count: 140, data_type_count: 10`) + statistics + a 140-row
  `| Category Name | Parameter Count | Link |` table. Entry point for browsing; the
  agent rarely reads it past the table.
- **`data_types/<type>.md`** (9 files; `double` alone covers 9,859 params):
  frontmatter (`data_type_name, parameter_count`) + plain-English COM semantics
  + a `| Parameter Name | Category | Units | Description |` cross-cut table. Lets the
  LLM answer "which array-typed thermal params exist?" without scanning parameters.
- **`reports/coverage.md`**: 13,005 rows → 13,004 unique; 581 missing descriptions
  (4.47%), 5,314 without units (40.86%), 0 missing categories; full per-category
  histogram. **`duplicates.md`**: which name collided and how it was resolved.
  **`missing_descriptions.md`**: audit list of `No description` sheets the LLM must
  treat as low-confidence.

#### 6.6 The link graph — how files are connected

All cross-references use Obsidian `[[path|label]]` links, so the wiki is a navigable
graph, not a pile of files:

- Parameter → Category (`[[motorcad/parameter_database/categories/Magnetics|Magnetics]]`)
- Parameter → Data type (`[[motorcad/parameter_database/data_types/double|double]]`)
- Parameter → ~10 Related parameters (same-subsystem neighbours, e.g. `ShaftTorque`
  ↔ `ShaftTorqueCalculationMethod` ↔ `LoadPoint_*_Array`)
- Parameter → Theory (`[[equations/torque-equation]]`, `[[concepts/torque-ripple]]`)
- Category → each Parameter (table rows); Data-type → each Parameter (table rows)
- `motorcad/index.md` → database index + reports + `workflow.md` / `parameters.md` /
  `result_fields.md` / `pymotorcad-*.md`; top-level `index.md` → `motorcad/index`
  → `parameter_database/index` (three-hop navigation spine).

```mermaid
flowchart LR
    TOP["wiki/index.md"] --> MCI["motorcad/index.md"]
    MCI --> PDI["parameter_database/index.md"]
    MCI --> WF["workflow.md, parameters.md, result_fields.md"]
    MCI --> API["pymotorcad-*.md guides"]
    PDI --> CAT["categories/*.md: 140 sheets"]
    PDI --> DT["data_types/*.md: 9 sheets"]
    PDI --> REP["reports/*.md: audits"]
    CAT --> PAR["parameters/*.md: about 13k sheets"]
    DT --> PAR
    PAR --> PAR
    PAR --> THEORY["equations, concepts"]
    TOP --> THEORY
    TOP --> GUIDE["design_guidelines, topologies"]
```

The `.obsidian/` cache preserves this graph for human browsing; the LLM traverses
the same edges textually via `read` on the linked `page_path`.

#### 6.7 How the LLM stores to and retrieves from the wiki at runtime

Only four verbs exist (`src/tools/wiki/wiki_tool.py` → `wiki_tool(action, query,
page_path, content, scope, offset, limit, max_chars)`), all returning JSON:

| Verb | What it does | Guards |
|---|---|---|
| `list` | Enumerate all `.md` paths (workspace-relative, `offset`/`limit` paginated, cap 1000) | Path traversal check via `_safe_wiki_path` (resolve + must stay under `WIKI_ROOT`) |
| `search` | **Two-tier retrieval** (below) | Skips files > 2 MB; per-line matches capped (`limit`, default 50, max 100); match text truncated to 300 chars |
| `read` | Return `page_path` slice (`offset`, `max_chars` default 12k, clamp 500–100k, `truncated` + `next_offset` for paging) | Same traversal check; missing file → structured error, not exception |
| `write`/`update` | Create/overwrite a page (auto-`mkdir parents`, 200k-char cap) | Same traversal check; how the agent *stores* new knowledge (experiment notes, new pages) |

```mermaid
flowchart TD
    Q["wiki_tool search(query)"] --> RX{"Looks like an exact parameter name?"}
    RX -- yes --> T1{"Tier 1: parameters/query.md exists?"}
    T1 -- hit --> HIT(["exact_parameter_match, under 2 ms"])
    T1 -- miss --> T2
    RX -- no --> T2["Tier 2: indexed scan of categories and curated pages"]
    T2 --> M{"Any matches?"}
    M -- yes --> OUT(["Ranked line matches: title first, then density"])
    M -- no --> PL{"Query parameter-like?"}
    PL -- yes --> T3["Tier 3: scope all, scan 13k detail sheets"]
    PL -- no --> NONE(["No matches"])
    T3 --> OUT
```

**Tier 1 — Fast-path exact match (`_exact_parameter_sheet`, < 2 ms, zero scan).**
If `query` matches `^[A-Za-z][A-Za-z0-9_\[\]]*$` (≤ 80 chars) the tool probes
`motorcad/parameter_database/parameters/<query>.md` directly. On hit it returns
`{"exact_parameter_match": <rel>, "matches": […], "hint": "Full spec via
wiki_tool(action='read', page_path='<rel>')"}`. Example: `search("ShaftTorque")`
resolves instantly; the agent then `read`s the full 81-line spec sheet (type,
units `Nm`, `o/p`, description, neighbours) before emitting
`mc.get_variable("ShaftTorque")`. No directory walk, no context burn.

**Tier 2 — Indexed keyword search (`scope="indexed"`, default).** Walks every
`.md` *except* `parameters/` (`_SEARCH_SKIP_DIRS`), i.e. the 140 category sheets
plus all curated theory/API pages. Each file is scored by `_score_file`
(title-contains-query ≻ body-hit-density ≻ per-term hits, with multi-word queries
split into `len > 2` terms), files ranked title-first then hit-density, and
per-line hits returned with `page` + `line_number`. Example: `"flux barrier width"`
matches rows inside `categories/Dimensions.md` (e.g. barrier/web/diameter entries);
the agent reads the category rows to pick the exact name, then `read`s
`parameters/<Name>.md` for the authoritative sheet. Typical cost: a few MB scanned,
well under a second — versus > 30 s for a naive full-tree grep.

**Tier 3 — Full-scan fallback (`scope="all"`).** Only if indexed search returns zero
matches *and* the query looks parameter-like, `wiki_tool` re-invokes itself once
with `scope="all"` (all 13k detail sheets). Slow path of last resort; keeps recall
at 100% without paying the cost on the common path.

**Parallel fan-out (`wiki_search_many`, `src/tools/batch_tools.py`).** Up to 5
queries per call (each capped 1–100 matches), invoking the same `search` path per
query and returning `per_query[{query, status, matches, exact_parameter_match,
files_scanned, files_matched}]`. Parallel-safe (read-only, no solves, no writes),
so the agent batches 3–5 independent lookups in one turn instead of N sequential
round trips. (`batch_validate_params`, same file, is the analogous fan-out for
spec validation, capped at 20 candidates.)

**Research-path retrieval (`src/research/nodes/collect_context.py`).** The LangGraph
research subgraph mirrors the same discipline without LLM calls: `_list_wiki_pages`
skips `parameters/`, `_read_page` skips files > 1 MB, candidates are ranked by
token-overlap + exact-phrase hits + title hits (`score = overlap + 2·phrase +
3·title`), top 8 kept, each truncated to a 2,000-char snippet. The final report is
further capped at 12k chars (`_truncate_report`), so research synthesis can never
flood the orchestrator's context.

**Policy harness.** `AGENTS.md` anti-hallucination rules make the search mandatory:
any `set_variable`/`get_variable` name not in the pre-verified common list
(`ShaftTorque`, `PhaseAdvance`, `DCBusVoltage`, …) **must** be resolved via
`parameter_database` first, wrapped in `safe_get`/`safe_set` that raise
`RuntimeError` naming the variable on failure, with `show_magnetic_context()`
before EMag calls. The `motor-explore` subagent (`src/agent/factory.py`) is *structurally*
given `wiki_tool`, `research_subgraph`, `validate_motor_params`,
`score_motor_result` and read-only FS tools — but no execution, write, delete, or
web tools — so exploration can traverse the whole graph without ever checking out
a Motor-CAD license.

#### 6.8 Worked retrieval examples

```mermaid
sequenceDiagram
    participant A as Agent
    participant W as wiki_tool
    participant DB as parameter_database

    Note over A,DB: READ path - known name
    A->>W: search PhaseAdvance
    W->>DB: probe parameters/PhaseAdvance.md
    DB-->>W: exact match
    A->>W: read page
    W-->>A: i/p, double, EDeg
    A->>A: emit safe_set for PhaseAdvance

    Note over A,DB: DISCOVERY path - unknown name
    A->>W: search rotor bridge thickness
    W->>DB: indexed scan, skips parameters/
    W-->>A: category and guideline hits
    A->>W: read categories/Dimensions.md
    W-->>A: rows Bridge_Thickness and related
    A->>W: read parameters/Bridge_Thickness.md
    W-->>A: units, default, neighbours
    A->>A: emit safe_set for Bridge_Thickness

    Note over A,DB: SYNTHESIS path
    A->>W: research_subgraph question
    W-->>A: 12k-capped report with claims, equations, conflicts
```

#### 6.9 Why this shape — the numbers behind the design

| Constraint | Value | Design response |
|---|---|---|
| Parameter detail corpus | ~13k files / ~64 MB | Never scanned by default; category sheets index them |
| Fast-path exact lookup | < 2 ms, zero I/O walk | Filename = automation string; regex-gated direct probe |
| Naive full-scan cost | > 30 s + context overflow | Two-tier (indexed → fallback-only-on-miss) |
| Oversized-file guards | 2 MB skip (search), 1 MB skip (research) | Prevents one giant sheet/log from blowing the window |
| Read granularity | 12k-char default, 500–100k clamp, `next_offset` paging | Large category tables (e.g. `Dimensions.md`, 529 lines) pageable |
| Write granularity | 200k-char cap, auto-mkdir | Bounded knowledge accumulation, no runaway pages |
| Ranked retrieval | title ≻ density; research `overlap + 2·phrase + 3·title`, top-8 × 2k chars | Category sheets and aptly-titled theory win deterministically |
| Batch efficiency | `wiki_search_many` ≤ 5 queries; `batch_validate_params` ≤ 20 candidates | One tool turn replaces N sequential lookups |
| Provenance | `source_file` + `confidence` + `type` frontmatter on every sheet; `log.md` chronology | Every LLM claim traceable to `ActiveXParameters.xlsx` or a curated source |

---

### 7. LangGraph Research Subgraph (`src/research/`)

The research subgraph is a specialized LangGraph application designed to synthesize local technical knowledge into structured reports.

```mermaid
flowchart TD
    Q["Research question"] --> N1["1. normalize_question - LLM call 1"]
    N1 -- parse error --> FB1["Regex stopword fallback"]
    N1 --> N2
    FB1 --> N2["2. collect_context - zero LLM calls"]
    N2 --> RANK["Rank: overlap + 2 x phrase + 3 x title, top 8, 2000 chars each"]
    RANK --> N3["3. synthesize_research_report - LLM call 2"]
    N3 -- schema fail --> FB2["Strict fallback dictionary"]
    N3 --> VAL["Pydantic ReportOutput validation"]
    FB2 --> TR
    VAL --> TR["_truncate_report: 5 items per list, 12k chars"]
    TR --> OUT(["Structured JSON report to orchestrator"])
```

#### Functional `@entrypoint` Pipeline (`graph.py`)
Rather than maintaining an older `StateGraph` builder with complex channels, the pipeline uses LangGraph's functional `@entrypoint` syntax:
```python
@entrypoint()
async def _research_pipeline(state: ResearchState) -> dict[str, Any]:
    _step(state, normalize_question)
    _step(state, collect_context)
    _step(state, synthesize_research_report)
    return state.get("report", {...})
```

#### Context Protection & Truncation
The research subgraph is invoked via the `research_subgraph` tool. To ensure the generated report does not flood the primary orchestrator's context window, `_truncate_report()` serializes the JSON, caps list fields (such as extracted claims and equations) to 5 items each, and enforces a hard ceiling of 12,000 characters.

---

### 8. Security Governance & HITL Gates (`src/tools/files.py`, `src/tools/search/`)

The architecture enforces strict permission boundaries to prevent unintended side effects:

#### The File Deletion Policy
- Generated scripts executed inside Motor-CAD are **forbidden from deleting files**; the static safety scan immediately aborts any code importing `shutil` or calling `os.remove`.
- The **only** sanctioned way to delete a file or empty directory is via the `delete_file` tool (`src/tools/files.py`).
- Every `delete_file` call invokes `request_hitl_approval()`, prompting the user in the terminal. In headless environments (tests, servers), it fails closed unless `DELETE_REQUIRE_APPROVAL=0` is explicitly set. It refuses to delete root directories, non-empty directories, or non-existent files.

#### Human-In-The-Loop Web Search (`tavily_search`)
To prevent unauthorized internet access or leaking proprietary motor specifications to external APIs:
- Web search via Tavily is gated behind `get_hitl_enabled()`.
- When enabled (the default), any agent call to `tavily_search` displays an interactive prompt in the CLI:
  ```text
  [HITL APPROVAL REQUEST]
  Tool: tavily_search
  Query: "IE5 efficiency standards IEC 60034-30-2"
  Approve? [y/N/always]:
  ```
- The user can approve once (`y`), reject (`n`), or disable HITL for the session (`always` or `/hitl off`).

---

## The Two-Phase Motor Optimization Lifecycle

To illustrate how all architectural components cooperate during an optimization run, consider an autonomous design cycle for an electric machine:

```mermaid
flowchart TD
    subgraph P1["Phase 1 - coarse global exploration"]
        A1["Read bounds from spec.json"] --> A2["latin_hypercube n=30, seed=42"]
        A2 --> A3{"validate_motor_params"}
        A3 -- invalid --> A4["Skip, no solve"]
        A3 -- valid --> A5["Motor-CAD EMag solve"]
        A5 --> A6["Print CANDIDATE_RESULT"]
        A6 --> A7["Auto-score and append to ledger"]
        A7 --> A8["best_by_objective"]
    end

    subgraph P2["Phase 2 - local coordinate refinement"]
        B1["neighbors(best, steps): 2N candidates"] --> B2{"validate"}
        B2 -- valid --> B3["Solve, log, score"]
        B2 -- invalid --> B1
        B3 --> B4{"Improved objective?"}
        B4 -- yes --> B5["Keep, back up best_so_far.mot"]
        B4 -- no --> B6["Discard"]
        B5 --> B7{"has_converged?"}
        B6 --> B7
        B7 -- no --> B1
    end

    A8 --> B1
    B7 -- yes --> Z(["Final geometry saved as best_so_far.mot"])
```

### The Generated Script Contract
Every script synthesized by the agent must adhere to the 10-point contract defined in `AGENTS.md`:
1. Discover unknown variables in `workspace/wiki/motorcad/parameter_database/` first.
2. Validate candidates with `validate_motor_params` before solving.
3. Wrap all API calls in `safe_get` and `safe_set` functions that fail loudly with the variable name.
4. Always call `mc.show_magnetic_context()` prior to invoking electromagnetic methods.
5. Apply operating points from `spec.json` (speed, control angle, voltage).
6. Respect `locked` parameters; only vary geometry listed in `params`.
7. Back up `best_so_far.mot` before mutating geometry.
8. Use seeded `src.motor.sweep` helpers for all sampling.
9. Print one `CANDIDATE_RESULT: {"params": {...}, "results": {...}}` JSON line per candidate.
10. Contain zero banned primitives (`shutil`, `os.system`, `subprocess`, `socket`, `eval`).

---

## Comprehensive Failure Modes & Resilience Patterns

| Failure Mode | Root Cause | System Defense / Architectural Mitigation |
|---|---|---|
| **License Starvation** | Overlapping agent calls attempt to start parallel Motor-CAD solves | Global mutex `_EXEC_LOCK` queues callers for 30s, then returns `status: "busy"` with `retry_after_s: 5`. |
| **Runaway Solver Loops** | Buggy script loops indefinitely or repeated FEA solves fail | Solve budget (`MOTORCAD_MAX_SOLVES=200`) and consecutive failure circuit breaker (trips at 8 failures). |
| **Silent Variable Misspelling**| Guessing Motor-CAD parameter strings sets wrong properties | Mandatory parameter database search; `_exact_parameter_sheet` fast-path; safe wrappers raise `RuntimeError`. |
| **Context Window Blowup** | Dumping 13k parameter spec files or entire simulation logs into prompt | Two-tier wiki search (indexed category sheets vs detail sheets); stdout/stderr head/tail truncation; 12k char research report cap. |
| **Prompt Amnesia Across Turns**| Re-running searches or re-reading files on every turn | Persistent LangGraph checkpointing (`SqliteSaver`) keyed to stable session `thread_id`. |
| **Malicious or Destructive Code**| Agent attempts `os.remove` or process spawning in generated scripts | AST-based static safety scan strips comments/strings and blocks execution before code touches disk. |
| **Invalid CAD Geometry** | Rotor flux barriers intersect shaft or violate manufacturing limits | Pre-solve `validate_parameters()` catches violations in <1ms before committing to a 90s FEA solve. |
| **Unresponsive Subprocess** | Motor-CAD hangs during meshing or mesh convergence fails | Clamped subprocess timeouts (`_MIN_TIMEOUT=60s`, `_MAX_TIMEOUT=3600s`) kill hanging processes cleanly. |
| **Accidental Model Mutation** | Subagent mutates reference `.mot` file during exploration | `motor-explore` subagent physically lacks execution and write tools; reference `.mot` files are backed up to `models/`. |

---

## Testing Strategy & Verification Suite

The repository maintains an extensive test suite in `tests/`:

```
tests/
├── test_smoke.py                   # Environment, import integrity, and syntax checks
├── test_error_handling.py          # Edge-case error capture & diagnostic formatting
├── test_sandbox_backend_fixes.py   # Windows path normalization & backend resolution
├── test_tool_optimization.py       # Batch tool execution & latency tests
├── test_cli/
│   ├── test_cli_commands.py        # Slash command dispatch, /project, /model, /budget
│   ├── test_model_discovery.py     # Zen model catalogue fetching, TTL caching, fallbacks
│   └── test_project_commands.py    # Project creation, switching, and pointer validation
├── test_config/
│   ├── test_fallback_preflight.py  # Preflight check panel rendering & warning states
│   └── test_providers.py           # Provider profile resolution (Zen, NIM, Groq, OpenRouter)
├── test_execution/
│   ├── test_code_execution_tool.py # Script creation, execution, and stdout capture
│   ├── test_motorcad_integration.py# PyMotorCAD COM interface mocking & safe wrappers
│   └── test_safety_budget.py       # Safety scanner, mutex locks, budget, breaker logic
├── test_motor/
│   ├── test_spec.py                # Spec loading, active resolution, and schema validation
│   ├── test_validate.py            # Geometric bounds, order chains, and locked parameter rules
│   ├── test_scoring.py             # Objective function scoring and metric derivation
│   ├── test_sweep.py               # Latin Hypercube sampling and coordinate descent
│   └── test_ledger.py              # JSONL experiment ledger logging & best-result queries
├── test_tools/
│   └── test_delete_file.py         # HITL-gated deletion, root protection, empty dir rules
└── test_wiki/
    └── test_wiki_tool.py           # Exact parameter fast-path, indexed category search
```

### Running the Test Suite
```bash
# Run the complete test suite
python -m pytest tests/ -v

# Run safety and execution guardrail tests
python -m pytest tests/test_execution/ -v

# Run motor domain validation and scoring tests
python -m pytest tests/test_motor/ -v
```

---

## Architecture Decision Records (ADR Summary)

| ADR ID | Decision Title | Status | Primary Rationale & Architectural Impact |
|---|---|---|---|
| **ADR-001** | DeepAgents Runtime Adoption | Approved | Replaced ~2,500 lines of custom filesystem/memory tools with native DeepAgents primitives; unified ReAct loop. |
| **ADR-002** | LangGraph Research Subgraph | Approved | Retained LangGraph strictly for structured, deterministic multi-document research; streamlined to 3-node pipeline. |
| **ADR-003** | Per-Project Folder Isolation | Approved | Replaced global/hardcoded machine specs with `workspace/projects/<slug>/`; decoupled codebase from machine prototypes. |
| **ADR-004** | AST Code Safety Scanning | Approved | Blocked destructive OS primitives, network exfiltration, and process spawning in generated scripts prior to execution. |
| **ADR-005** | Single-Instance Mutex Lock | Approved | Prevented COM deadlocks and race conditions by serializing Motor-CAD execution with queued polling. |
| **ADR-006** | Pre-Solve Geometry Validation | Approved | Established `validate_motor_params` as the pre-solve gate; eliminated expensive 90s solver aborts on invalid geometry. |
| **ADR-007** | Two-Tier Parameter Database | Approved | Divided 13,004 parameters into category metadata and exact-match fast paths, preventing context window exhaustion. |
| **ADR-008** | HITL Gating for Destructive Ops | Approved | Mandated explicit interactive user approval for file deletions (`delete_file`) and external web queries (`tavily_search`). |

---

## Conclusion & Technology Blueprint Summary

`motor-deepagent` demonstrates how to build an AI engineering agent for high-stakes, hardware-critical domains. Rather than relying solely on prompt engineering, the architecture embeds domain knowledge directly into **structural constraints**:
- It protects commercial software licenses with **mutex locks, solve budgets, and circuit breakers**.
- It guarantees code safety via **AST tokenized denylists**.
- It eliminates CAD parameter hallucination through a **13,000-parameter indexed specification database**.
- It ensures geometric legality via **sub-millisecond pre-solve validation**.
- It maintains auditability through an **append-only experiment ledger**.

This multi-layered approach transforms the LLM from an unconstrained script generator into a disciplined, reliable partner for electric machine design.
