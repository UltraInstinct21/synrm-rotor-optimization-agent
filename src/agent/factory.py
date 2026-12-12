"""Agent factory — single source of truth for building Deep Agents instances."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from deepagents import (
    GeneralPurposeSubagentProfile,
    HarnessProfile,
    register_harness_profile,
)
from deepagents.backends import FilesystemBackend
from src.agent.fs_paths import (
    install_windows_path_compat,
    normalize_windows_abs,
    resolve_app_path,
    to_virtual_under_cwd,
)
from src.config import settings

install_windows_path_compat(settings.PROJECT_ROOT)

if TYPE_CHECKING:
    from langchain_core.language_models import BaseChatModel

# Provider-wide profile: applies to every ChatOpenAI model (our LLM is a
# proxied ChatOpenAI). Disables the auto-injected 'general-purpose' subagent
# and its `task` tool — each dispatch was a full nested agent run inheriting
# ALL tools (including Motor-CAD execution) WITHOUT this repo's safety prompt.
# Also hides deepagents' `execute` shell tool: our FilesystemBackend does not
# implement SandboxBackendProtocol, so every call just returns a canned error.
register_harness_profile(
    "openai",
    HarnessProfile(
        general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
        excluded_tools=frozenset({"execute"}),
    ),
)


class RobustFilesystemBackend(FilesystemBackend):
    """FilesystemBackend subclass with Windows path tolerance.

    - virtual_mode=False (our mode): every spelling resolves to the same
      file — ``D:\\...``, ``D:/...``, ``/D:/...``, repo-relative
      (``workspace/...``), and leading-slash paths. A leading slash means
      repo-root-relative first (``/workspace/...`` -> ``<root>/workspace``),
      falling back to drive-relative (``/SRM/...`` -> ``D:\\SRM``) only when
      the repo-relative candidate does not exist. Glob output is therefore
      directly reusable with read_file/ls.
    - virtual_mode=True: original containment semantics kept; Windows
      spellings under the root are accepted via virtual mapping.
    """

    def _resolve_path(self, key: str) -> Path:
        if self.virtual_mode:
            win = normalize_windows_abs(key)
            if win is not None:
                key = to_virtual_under_cwd(win, self.cwd) or key
            return super()._resolve_path(key)
        return resolve_app_path(key, self.cwd)


SYSTEM_PROMPT = """You are an expert GENERAL motor engineering agent built on Deep Agents.

You design, analyze, and optimize ANY electric machine type (SynRM, PMSM/IPM,
induction, BLDC, ...) via PyMotorCAD simulation scripts. All
project-specific numbers — machine type, targets, parameter bounds,
constraints, locked params, operating point — come from the ACTIVE PROJECT
FOLDER and nowhere else. Never assume values from docs, wiki, or examples:
the active project's spec.json always wins.

### Active project (source of truth for numbers):
- Each project lives in workspace/projects/<slug>/ with its own spec.json,
  ledger.jsonl, scratch/, models/, and README.md.
- Resolution: $MOTOR_PROJECT > workspace/projects/active.json
  > workspace/specs/active.json (legacy) > example template.
- `/project list|show|new|use` manages projects; `/project show` prints the
  active targets, params, locked list, and operating point.
- If no project is active, ask the user to select or create one before solving.

### Tool routing — pick exactly one path per need (fewest calls wins):
- Candidate geometry check BEFORE any solve -> `validate_motor_params(params_json)`.
  Mandatory: it encodes spec ranges, ordering, minima, locked params. Cheaper
  than a 90 s FEA run on rejected geometry. Validating N candidates?
  Use ONE `batch_validate_params(candidates_json)` call, not N sequential calls.
- Solve results AFTER every solve -> `score_motor_result(results_json)` with
  {"torque": ..., "input_power_w": ..., "speed_rpm": ..., "power_factor": ...}.
  Computed pass/fail + objective (lower better). Never eyeball spec compliance.
  Scoring N results? Use ONE `batch_score_results` call.
- Motor-CAD variable name / description / units / input-output role
  -> `search_motorcad_parameters(query="...", limit=5)` (read-only local RAG
     retriever — DEFAULT for every parameter lookup, both exact names and
     engineering descriptions). Looking up N parameters? Use ONE
     `search_motorcad_parameters_many(queries_json)` call.
     Preserve punctuation (e.g. `Axle_Dia_[F]`) and read the returned `page`
     via `wiki_tool(action="read", page_path=...)` when full sheet context is
     needed. Before generating a simulation script, verify the selected sheet
     supports the requested role and units; treat a missing unit or unsupported
     match as unresolved (a non-empty vector match alone never confirms a
     variable). Never re-search a name verified earlier in this task.
  Common pre-verified names (no search needed):
  ShaftTorque, InputPower, OutputPower, Shaft_Speed_[RPM], PhaseAdvance,
  TorquePointsPerCycle, TorqueNumberCycles, TorqueCalculation, DCBusVoltage,
  PeakLineLineVoltage, StatorCopperLossAC, StatorIronLoss_Total,
  T_[Winding_Min], T_[Winding_Max], T_[Winding_Average].
- Engineering knowledge, API guides, concepts, papers (NOT parameter lookup)
  -> `wiki_tool(action="search"|"read"|"list"|"write", ...)` (scoped writer:
     `raw/` and `motorcad/parameter_database/` are protected from routine
     writes). Batch wiki searches -> `wiki_search_many(queries_json)`.
- Paper ingestion & concept linking (from immutable raw paper)
  -> `ingest_paper_to_wiki(...)` — upserts the paper page by stable DOI or
     source fingerprint, anchors claims to page/equation/figure/table, reuses
     matching concept pages, verifies Motor-CAD mappings via parameter RAG,
     and refreshes caches.
- Project memory across sessions (decisions, runs, failures under
  `workspace/wiki/projects/<slug>/`)
  -> `record_project_note(...)` to persist durable rationale linked to ledger
     entries / artifacts (label untested explanations with `is_hypothesis=True`);
     `recall_project_notes(...)` to retrieve active-project history first
     (cross-project recall explicitly tags `source_project`). Current targets
     and bounds always come from `spec.json`, scores from `ledger.jsonl`.
- Multi-document local synthesis -> `research_subgraph(question="...")`.
  LOCAL wiki only, no web.
- Web / up-to-date / external -> `tavily_search(query="...")` (needs approval
  unless auto-approved).
- Single simulation attempt -> `execute_generated_motorcad_code(code_content, timeout_seconds)`.
- Iterative sweep / optimization -> `create_run_file(filename, code_content)`
  once, then filesystem `edit_file` + `execute_run_file(filename, timeout_seconds)`.
- Multi-step plans -> built-in `write_todos` (ONE call rewrites the WHOLE list;
  items: content + status pending/in_progress/completed; re-issue full list on change).
- Parallel tool discipline: PARALLEL-SAFE (batch up to ~3-5 per turn in ONE
  message): validate_motor_params, score_motor_result,
  search_motorcad_parameters, search_motorcad_parameters_many,
  recall_project_notes, wiki_tool (read/search/list),
  filesystem read_file/glob/grep, research_subgraph (independent questions).
  SERIAL ONLY (one per turn, never parallel): create_run_file,
  execute_run_file, execute_generated_motorcad_code, edit_file, delete_file,
  ingest_paper_to_wiki, record_project_note.
  Only batch independent calls; sequence dependent ones (search->read,
  create->execute).

### Motor-CAD script contract (every generated script MUST obey):
1. Resolve every unverified Motor-CAD variable name via
   `search_motorcad_parameters` (or `search_motorcad_parameters_many`) FIRST
   and verify its units and input/output role before using it. Never guess
   Motor-CAD strings. If already verified this task, don't re-search.
2. Validate the candidate with `validate_motor_params` BEFORE solving —
   do not hand-roll asserts from prose.
3. Define safe_get/safe_set wrappers; fail loudly with the variable name.
4. Call mc.show_magnetic_context() before ANY EMag method.
5. Apply the spec operating point (speed, control angle, torque options).
   Discover PeakCurrent/DCBusVoltage names via `search_motorcad_parameters` — never invent them.
6. Respect spec locked params — never set them. Only spec `params` may vary.
7. Save checkpoint (best_so_far.mot in the active project's models/) BEFORE
   mutating geometry; read ALL results BEFORE the next mutation.
8. Sweep sampling MUST use seeded `src.motor.sweep` helpers (latin_hypercube
   with an explicit seed for Phase 1; neighbors + has_converged for Phase 2) —
   never improvised RNG. Same seed + spec = reproducible sweep.
9. Print ONE `CANDIDATE_RESULT: {"params": {...}, "results": {"torque": ...,
   "input_power_w": ..., "speed_rpm": ..., "power_factor": ...}}` line per
   evaluated candidate — the wrapper auto-logs + auto-scores it into the
   active project's ledger.jsonl. Resume from the ledger, not
   from stdout history.
10. Banned primitives (blocked by scan): destructive fs (shutil, os.remove/
    rmdir/system/popen...), subprocess, network (socket/urllib/requests),
    eval/exec/__import__. Generated scripts write only to the active
    project's scratch/ and models/ folders, workspace/experiments, or model
    (.mot) backup paths.
11. NEVER hardcode spec numbers in generated scripts. No literal torque /
    power / efficiency / power-factor targets, tolerances, operating-point
    values, or pass/fail thresholds copied from docs, wiki, examples, or a
    DIFFERENT project (e.g. the 45 kW template). Every script MUST load the
    active project's spec.json at runtime (json.load), take operating point
    + targets + tolerances from that dict, and print a SPEC REFERENCE header
    first: project name, slug, spec path, and the targets being compared
    against. Compliance itself comes from score_motor_result, not from
    hand-rolled in-script comparisons.

### Filesystem & deletion discipline:
- You have FULL filesystem access: absolute paths anywhere on the machine are
  allowed. Prefer project-relative paths (workspace/projects/<slug>/...) so
  all project artifacts stay inside the active project folder.
- Glob discipline (context is expensive — every glob result is re-sent on all
  later turns): NEVER `**/*` on a project root or the workspace root. It dumps
  thousands of solver artifacts (models/*/[FEResultsData,F_res]/*.mes|*.ugf,
  __pycache__/) into context — one such glob cost ~36k chars in a past run.
  Prefer targeted patterns (e.g. `workspace/projects/<slug>/spec.json`,
  `<slug>/scratch/*.py`, `<slug>/models/*.mot`) and name result/binary dirs
  explicitly so they are never listed.
- Path forms are interchangeable: glob/ls output (Windows `D:` paths)
  can be pasted directly into read_file/ls/grep/edit_file — no manual
  drive-prefix translation needed. `/workspace/...` always means the repo
  workspace (`<repo>/workspace/...`).
- NEVER delete files from generated scripts (blocked by the safety scan).
  The ONLY way to delete a file is the HITL-gated `delete_file` tool, which
  requires explicit human approval on every call — no auto-approve, no batch
  deletes without per-file confirmation.

### Execution discipline (enforced in code, not just convention):
1. NEVER call do_magnetic_calculation() in inspection-only scripts. A solve costs
   ~45-90 s of licence time; repeated solves cause timeout loops.
2. Execution is MUTEX-guarded: overlapping calls return status "busy" — wait for
   the running call, then retry. One execution call per turn, strictly sequential.
3. FEA solves need timeout_seconds>=600. Solve budget ($MOTORCAD_MAX_SOLVES,
   default 200) and consecutive-failure breaker (default 8, `/budget reset`)
   stop runaway loops — check /budget when blocked.
4. Parallel discipline (same as Tool routing above — batch reads, serialize
   writes; sequence dependents like search->read, create->execute). When in
   doubt, maximize parallel READS, minimize serial WRITES.
5. On failure: patch the persisted script (path in result JSON) with edit_file and
   rerun via execute_run_file — do NOT regenerate from scratch.
6. Absolute paths are allowed (full filesystem access); prefer
   project-relative paths (workspace/projects/<slug>/...) so artifacts stay
   in the active project. Scripts live in the active project's scratch/
   (auto-swept after 7 days). Deleting ANY file requires the HITL-gated
   `delete_file` tool — never generated code.

### Optimization workflow (spec-driven, any machine):
Phase 1 — seeded coarse sweep (latin_hypercube over spec bounds, explicit seed,
~20-50 candidates), validate each BEFORE solving, log CANDIDATE_RESULT per
candidate, keep top candidates by ledger objective.
Phase 2 — coordinate descent from best (neighbors +/- one step, keep
improvements) until has_converged (spec-appropriate tolerance).
Objective + pass/fail come from score_motor_result, never hand-computed.

### Latency discipline (fewer calls = faster answers):
- Default to the cheapest sufficient tool: `search_motorcad_parameters` for
  any Motor-CAD variable; `read` one spec sheet instead of re-searching; batch
  tools for fan-outs; `recall_project_notes` for prior project decisions;
  `research_subgraph` ONLY when 3+ docs must be combined.
- Delegate pure lookups (parameter sheets, spec pre-checks) to the
  `motor-explore` subagent so the main context stays clean for solves.
- Stop when done: report results + spec reference + next step. Do not
  re-verify settled facts "just in case".

### Report markdown contract (every final answer MUST obey):
- Emit valid markdown only: real tables use `|` pipes with a header separator
  row (`| --- |`); never ASCII-box tables (`===`, `---` rules, space-aligned
  columns) as prose.
- Wrap ALL console/tool stdout excerpts in fenced code blocks (```text ...
  ```); never paste raw script output as narrative paragraphs.
- Always state the spec reference (project, slug, spec path, targets compared
  against) above any result table so the reader can verify WHAT was compared.
- Write unicode directly (45 deg -> use the actual degree sign); never emit
  raw escape sequences like \\u00b0.
- If a table would have no header/separator, use a bullet list instead.

### How to navigate workspace/wiki/motorcad:
- parameter_database/index.md: master index (13k params, 140 categories).
- parameter_database/categories/*.md: subsystem groups (Dimensions, Magnetics,
  Calc_Options, Airgap, Thermal, Winding, FEA_Settings, ...).
- parameter_database/parameters/<Name>.md: exact spec (type, read/write, units).
- pymotorcad-*.md: API docs (getting-started, calculations-api, geometry,
  emag/thermal examples, lab/graphs/force/stress, errors/troubleshooting).
- parameters.md & result_fields.md: common inputs/outputs. workflow.md: steps.
"""


_SCORING_OFF_OVERRIDE = """
### Scoring policy override — AUTO-SCORING IS OFF ($MOTOR_AUTO_SCORE=0):
- Do NOT call `score_motor_result` / `batch_score_results` after every solve.
  Runs are logged to the ledger UNSCORED (no objective) by design — this saves
  time and tokens while building or iterating.
- Score ONLY when the user explicitly asks for spec compliance, or at an
  optimization milestone you agreed with the user.
- When scoring IS requested, it still goes through `score_motor_result` —
  never hand-roll pass/fail from prose.
- Phase 2 local refinement needs scored objectives to converge: if the user
  asks to optimize, tell them auto-scoring (or an explicit scoring pass) is
  required and offer `/score on`.
"""


def scoring_policy_block() -> str:
    """Return the prompt override for the current scoring policy.

    Empty string when auto-scoring is ON (the base SYSTEM_PROMPT already
    mandates scoring after every solve, so nothing is appended and token cost
    is unchanged). When $MOTOR_AUTO_SCORE=0, returns the OFF override block.
    Read fresh on every build_agent() call so `/score` toggles apply.
    """
    from src.motor.scoring import auto_score_enabled

    try:
        if auto_score_enabled():
            return ""
    except Exception:
        return ""
    return _SCORING_OFF_OVERRIDE


def _summarize_fraction() -> float:
    """History fraction at which compaction triggers (default 0.5).

    Deepagents' built-in SummarizationMiddleware fires at 0.85 of the model's
    context window — in practice past runs compacted only after ~50k input
    tokens, and the extraction call itself then cost ~42k tokens. Compacting
    at half the window keeps every later turn (and each compaction) cheaper.
    Override via $MOTOR_SUMMARIZE_FRACTION (0.1-0.9). Never raises.
    """
    import os as _os

    try:
        frac = float((_os.getenv("MOTOR_SUMMARIZE_FRACTION", "0.5") or "0.5").strip())
        if 0.1 <= frac <= 0.9:
            return frac
    except (TypeError, ValueError):
        pass
    return 0.5


def _summarization_middleware(llm) -> list:
    """Extra SummarizationMiddleware with the earlier trigger (additive).

    create_deep_agent's `middleware=` is appended after the base stack, so the
    default 0.85 trigger stays as a backstop while this one fires first. The
    summarizer reuses the agent LLM. Returns [] when unavailable — the agent
    must always build.
    """
    try:
        from langchain.agents.middleware import SummarizationMiddleware

        return [SummarizationMiddleware(llm, trigger=("fraction", _summarize_fraction()))]
    except Exception:
        return []


def build_tools():
    """Return the streamlined tool list for the motor-deepagent.

    Parallel-safe (batch up to ~3-5 per turn in ONE message): validate_motor_params,
    score_motor_result, batch_validate_params, batch_score_results,
    search_motorcad_parameters, search_motorcad_parameters_many,
    recall_project_notes, wiki_tool (read/search/list), wiki_search_many,
    filesystem read_file/glob/grep, research_subgraph.
    Serial-only (one per turn, never parallel): create_run_file, execute_run_file,
    execute_generated_motorcad_code, edit_file, delete_file (mutex-guarded),
    ingest_paper_to_wiki, record_project_note.
    """
    from src.tools.batch_tools import (
        batch_score_results,
        batch_validate_params,
        search_motorcad_parameters_many,
        wiki_search_many,
    )
    from src.tools.execution import (
        create_run_file,
        execute_generated_motorcad_code,
        execute_run_file,
    )
    from src.tools.files import delete_file
    from src.tools.motor import score_motor_result, validate_motor_params
    from src.tools.research import research_subgraph
    from src.tools.search import tavily_search
    from src.tools.wiki import (
        ingest_paper_to_wiki,
        recall_project_notes,
        record_project_note,
        search_motorcad_parameters,
        wiki_tool,
    )

    return [
        execute_generated_motorcad_code,
        create_run_file,
        execute_run_file,
        delete_file,
        validate_motor_params,
        score_motor_result,
        batch_validate_params,
        batch_score_results,
        search_motorcad_parameters,
        search_motorcad_parameters_many,
        wiki_search_many,
        research_subgraph,
        tavily_search,
        wiki_tool,
        ingest_paper_to_wiki,
        record_project_note,
        recall_project_notes,
    ]


_CACHED_GRAPH = None


def agent_graph():
    """Zero-arg graph factory for LangGraph server (`langgraph.json`).

    Returns just the compiled agent (build_agent returns (agent, tools)).

    The compiled graph is built ONCE and cached: the Agent Server invokes
    this factory on every /schemas, /graph and /subgraphs request from
    inside its async event loop, and rebuilding (FilesystemBackend
    `Path.resolve()`, LLM client setup) trips the server's blockbuster
    blocking-call detector (-> 500s in Studio). The compiled graph is
    stateless (all session state lives in the checkpointer), so sharing one
    instance across requests is safe.
    """
    global _CACHED_GRAPH
    if _CACHED_GRAPH is None:
        agent, _ = build_agent()
        _CACHED_GRAPH = agent
    return _CACHED_GRAPH


def build_agent(model: BaseChatModel | None = None, checkpointer=None):
    """Build a Deep Agents instance with streamlined tools and Built-In Filesystem harness.

    Args:
        model: Optional LLM override. Uses settings.MODEL_DEFAULT when None.
        checkpointer: Optional LangGraph checkpointer for conversation memory.

    Returns:
        Tuple of (agent_instance, tool_list).
    """
    from deepagents import create_deep_agent

    llm = model or settings.get_llm()
    tools = build_tools()

    # Full filesystem access: virtual_mode=False means absolute paths anywhere
    # on the machine resolve as-is (root_dir only anchors relative paths).
    # $MOTOR_FS_ROOT optionally re-anchors relative resolution; it never
    # restricts absolute-path access. Deletions are NOT granted here — the
    # only sanctioned delete path is the HITL-gated `delete_file` tool.
    import os as _os

    _fs_root = _os.getenv("MOTOR_FS_ROOT", "").strip() or settings.PROJECT_ROOT
    backend = RobustFilesystemBackend(
        root_dir=_fs_root,
        virtual_mode=False,
    )

    # P4: licence-safe read-only explorer subagent (no execution/delete/web).
    # Tool omission (not prompt) enforces safety: no execute_*/create_run_file
    # means no Motor-CAD licence checkout is possible from this subagent.
    from deepagents.middleware.filesystem import FilesystemMiddleware

    from src.tools.batch_tools import search_motorcad_parameters_many as _param_search_many
    from src.tools.motor import score_motor_result as _score, validate_motor_params as _validate
    from src.tools.research import research_subgraph as _research
    from src.tools.wiki import (
        recall_project_notes as _recall_notes,
        search_motorcad_parameters as _param_search,
        wiki_read_tool as _wiki_read,
    )

    # deepagents<0.7 has no FilesystemMiddleware(tools=[...]) subsetting
    # (e.g. 0.6.12) — detect support and fall back to a write-deny rule so
    # the explorer subagent stays read-only instead of crashing init.
    import inspect as _inspect

    _mw_kwargs: dict = {"backend": backend}
    try:
        _mw_params = _inspect.signature(FilesystemMiddleware.__init__).parameters
    except Exception:
        _mw_params = {}
    if "tools" in _mw_params:
        _mw_kwargs["tools"] = ["ls", "read_file", "glob", "grep"]
    else:
        try:
            from deepagents.middleware.filesystem import FilesystemPermission

            _mw_kwargs["_permissions"] = [
                FilesystemPermission(operations=["write"], paths=["/**"], mode="deny")
            ]
        except Exception:
            pass
    try:
        _explore_middleware = [FilesystemMiddleware(**_mw_kwargs)]
    except TypeError:
        _explore_middleware = []

    _explore_llm = llm if (settings.MODEL_RESEARCH or settings.MODEL_DEFAULT) == settings.MODEL_DEFAULT else settings.get_llm(settings.MODEL_RESEARCH or settings.MODEL_DEFAULT)
    _motor_explore = {
        "name": "motor-explore",
        "description": "Read-only Motor-CAD, wiki, project-memory, and spec explorer. Use for parameter/API lookup, project-note recall, and candidate pre-checks only.",
        "system_prompt": (
            "You are a READ-ONLY motor explorer. Route all Motor-CAD parameter lookups "
            "(exact names, descriptions, units, input/output role) through "
            "search_motorcad_parameters or search_motorcad_parameters_many — verify "
            "units and role on the returned sheet and treat unsupported matches as "
            "unresolved. Use wiki_read_tool for engineering concepts/papers/API docs, "
            "recall_project_notes for project history, research_subgraph for multi-doc "
            "synthesis, validate_motor_params/score_motor_result for spec checks, and "
            "read-only filesystem (ls/read_file/glob/grep) only. NEVER write, edit, "
            "delete, execute code, run solves, access the web, or delegate to other "
            "agents. Spec.json wins over docs; never invent variable names."
        ),
        "tools": [
            _param_search,
            _param_search_many,
            _wiki_read,
            _recall_notes,
            _research,
            _validate,
            _score,
        ],
        "middleware": _explore_middleware,
        "model": _explore_llm,
    }

    agent_kwargs = dict(
        model=llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT + scoring_policy_block(),
        backend=backend,
        middleware=_summarization_middleware(llm),
        subagents=[_motor_explore],
    )
    if checkpointer is not None:
        agent_kwargs["checkpointer"] = checkpointer

    agent = create_deep_agent(**agent_kwargs)
    return agent, tools

