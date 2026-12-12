# General Motor-CAD MCP server — implementation plan and agent handoff

## Objective and scope

Build a Python Model Context Protocol server that lets an engineer use Motor-CAD from Codex, Claude Code, OpenCode, or another MCP harness. A user should be able to inspect an existing machine, discover applicable analyses, revise its design, run studies, and compare results. Support analysis of a fixed design with zero optimization variables. Support optimization by running the same studies over candidate revisions.

The central operation is `run_study(plan_id, request_id)`. A single EMag candidate evaluation is its first implementation. Other studies can produce temperature traces, efficiency maps, region-specific stresses, or coupled results. The harness owns conversation and design decisions. The server owns model identity, engineering checks, solver execution, and evidence.

This document supersedes the candidate-first scope of [the preliminary migration plan](motorcad-mcp-plan.md). Function names below are proposed interfaces. Bind them to verified API methods and variables for the target installation. Installed template coverage, licence capacity, and numerical reference cases still need verification.

## What generality means

| Dimension | Acceptance criterion |
|---|---|
| Machine breadth | Run the same engineering study on materially different machines using the excitation, controls, and outputs each actually supports. |
| Analysis depth | Run a sequence that passes data between Motor-CAD modules and preserves each intermediate result. |
| Harness portability | Submit work in one client, disconnect it, and retrieve the result from another. |
| Extensibility | Add a study through a schema, applicability rules, executor, extractor, and reference case while retaining the public tool contract. |

Maintain a matrix of installed machine template × study × Motor-CAD version. Track inspection, editing, solver execution, and result extraction independently. For each verified cell record a reference model, settings, expected outputs, tolerances, and observed version. Begin with the repo's BPM/BLDC and reluctance models. Add induction and wound-field synchronous reference cases early enough to test assumptions about slip and excitation.

## Repository migration map

| Existing implementation | Reuse or change |
|---|---|
| [Project management](../src/config/projects.py) | Reuse folder conventions and slug validation. Resolve the project, model, and dependencies once at submission. The existing active pointer remains useful for CLI discovery. Never use it to resolve an in-flight job. |
| [Machine specs](../src/motor/spec.py) | Add a reader for existing specs. Separate model metadata, study definitions, and optional search definitions. The current schema requires nonempty parameter bounds even for analysis of an existing model. |
| [Validation](../src/motor/validate.py) | Reuse lock and bound rules. Check requested writes separately from constraints on the resulting design. Fetch unchanged baseline values for ordering rules. Unknown inputs currently produce warnings and partial input can omit a conflicting neighbor. |
| [Scoring](../src/motor/scoring.py) | Preserve historical score interpretation. Version the new evaluator. Eliminate implicit 3000 rpm in new studies, preserve native efficiency, identify motor/generator sign conventions, and support upper limits as well as minimums and target bands. |
| [Sweep](../src/motor/sweep.py) | Reuse seeded continuous sampling. Add integer, categorical, and conditional variables. Select convergence by study objective and constraints. The current helper only compares the last two torques. |
| [Ledger](../src/motor/ledger.py) | Keep old JSONL entries readable. Add stable candidate/run IDs, revision identity, and evaluation version for new entries. Unknown provenance on a historical row stays unknown. |
| [Wiki lookup](../src/tools/wiki/wiki_tool.py) | Extract exact lookup and ranked search behind a plain Python service. Expose source, units, access, and data shape where known. Supplement catalogue entries with installation and model evidence. |
| [Execution wrapper](../src/tools/execution.py) | Its lock and budget are process-local. Its ledger hook parses captured stdout and is best effort. Move shared licence ownership and durable result capture into the worker. Keep the legacy script path separate from the public study API. |
| [Agent factory](../src/agent/factory.py) | Move engineering invariants out of prompts into service behavior. Keep CLI adapters calling the same core. |
| [Packaging](../pyproject.toml) | Add a lightweight MCP install path and a `motorcad-mcp` command. Keep solver dependencies on the worker. Verify launch from outside the checkout without LLM keys. |

Two concrete fixtures matter. The reviewed BLDC project contained 32 top-level model files and used a different speed key from the reluctance projects. The saliency project requested a metric absent from a generic torque-and-efficiency result. Model selection and result binding must therefore be explicit.

## Architecture and ownership

1. **Thin MCP server.** Handle typed requests and responses. Start with local stdio. Keep stdout for protocol traffic and stderr for diagnostics. Add authenticated Streamable HTTP when off-workstation clients are needed.
2. **Engineering services.** Resolve project identities, model revisions, changes, study plans, results, and design searches. Use plain Python interfaces so the existing CLI and MCP can share them.
3. **Capability registry and parameter index.** Describe applicability, native bindings, units, prerequisites, result extractors, and verification evidence. Compose common analysis behavior with family-specific handlers.
4. **Durable job and artifact store.** Use local SQLite initially for request IDs, jobs, reservations, captured results, and artifact metadata. Keep model files, large curves, and maps on disk. Retain JSONL as project history.
5. **Independent Windows worker.** Own Motor-CAD sessions and licence slots across clients. Start with one slot. Route coexisting CLI solves through the same coordinator before declaring simultaneous CLI/MCP use supported. Increase capacity only after verifying licence availability.

## Domain objects

| Object | Contents and responsibility |
|---|---|
| Project | Project ID, workspace, models, and optional policies. Design targets are optional. |
| ModelRevision | Immutable identity, parent, model fingerprint, change set, and relevant material, geometry script, or external file dependencies. |
| Capability | Study ID, applicable configurations and versions, prerequisites, schemas, and evidence. |
| Quantity | Value, unit, meaning, scope, and convention. Distinguish peak/RMS, phase/line, input/output and signed power as applicable. |
| StudyDefinition | Revision, study type, operating conditions, solver settings, requested channels, and optional acceptance limits. Inputs may describe a point, range, or time series. |
| StudyPlan | Frozen input fingerprint, resolved bindings, ordered steps, build/reuse decisions, missing inputs, and expected artifacts. |
| Run | Job ID, request ID, plan, state, diagnostics, timing, and worker ownership. |
| ResultSet | Native channels, derived quantities, units, axes, regions, validity, requirement checks, provenance, and artifact references. |
| DesignSearch | Variables, constraints, objectives, strategy, seed, budget, and constituent run IDs. |

Store a native efficiency measurement separately from a derivation. A successful calculation can return a failed engineering requirement. Missing evidence yields an unevaluable requirement. Keep those three outcomes distinct.

## Public MCP functions

| Proposed function | Responsibility and response |
|---|---|
| `get_environment()` | Report workspace, adapter versions, worker status, and configured versus observed installation details. |
| `list_projects()` | Discover accessible projects and readiness without launching a solver. |
| `list_models(project_id)` | Return baseline and revision IDs, filenames, and explicit defaults. Report ambiguous model selection. |
| `inspect_model(revision_id, sections)` | Return available template, winding, excitation, geometry, material, or cooling metadata with provenance and gaps. Cache by revision and installation. |
| `list_studies(revision_id)` | Evaluate the registry and return verified, missing-prerequisite, inapplicable, or unverified statuses with reasons. |
| `describe_study(revision_id, study_type)` | Return actual inputs, control modes, units, outputs, prerequisite data, and examples for this configuration. |
| `search_parameters(query, revision_id?, category?)` | Find exact native identifiers and source sheets. Include model applicability when established. |
| `read_model_data(revision_id, selections)` | Read bounded scalar or indexed values and supported entities. Return individual read diagnostics. |
| `validate_changes(revision_id, changes)` | Normalize units and check types, choices, locks, prerequisites, and resulting geometry. Return unresolved checks explicitly. |
| `apply_model_changes(revision_id, changes, request_id)` | Apply changes to an isolated copy, read back effective values, save a child revision, and identify stale analyses. |
| `list_templates()`, `create_model_from_template(...)` | Later, expose installed starting templates and create a tracked model with its dependencies. |
| `plan_study(revision_id, definition)` | Resolve native inputs and requested outputs, prerequisite builds, dependency reuse, and ordered solver steps. Return readiness or missing information. |
| `run_study(plan_id, request_id)` | Submit a ready plan. Return a durable run ID. Identical retries reuse the job. Reuse of a request ID with different inputs returns a conflict. |
| `get_run(run_id)` | Return state, step, progress where available, timestamps, failure reason, and result reference. |
| `cancel_run(run_id)` | Cancel queued work or request a safe stop for running work. Distinguish pending cancellation from a confirmed stop. |
| `get_results(run_id, selection?, detail?)` | Return summaries, scalar checks, slices of curves or maps, and references to full artifacts with units and axes. |
| `list_results(project_id, filters?, cursor?)` | Page through current and historical runs and find best comparable results. Handle old unscored records. |
| `compare_runs(run_ids, metrics, alignment?)` | Compare compatible results and explain differences in units, sign, model revisions, axes, aggregation, or operating conditions. |
| `plan_search(revision_id, variables, study, requirements, objectives, budget)` | Validate variable types and combinations, search strategy, objectives, and per-design study costs. |
| `run_search(search_plan_id, request_id)` | Execute a resumable search through the ordinary job coordinator. |
| `get_search_results(search_id, ranking)` | Return feasible designs, trade-offs, diagnostic failures, and links to supporting study runs. |

Ordinary MCP tools are sufficient for the first release. Optional resources can later expose parameter sheets, study definitions, and artifacts. Keep full-resolution data accessible without placing a dense result matrix in every client response.

## Internal execution functions

| Function | Role |
|---|---|
| `resolve_model_revision()` | Resolve explicit workspace, model, and dependencies and detect a changed source. |
| `load_capability_profile()` | Combine registry entries, installation metadata, and inspected model facts. |
| `resolve_quantity_binding()` | Bind a typed engineering quantity to a verified native variable, array location, method, or graph channel with conventions. |
| `validate_effective_design()` | Merge baseline and proposed changes and validate geometry, cross-field rules, locks, and units. |
| `resolve_study_dependencies()` | Identify prerequisite builds and previously calculated artifacts whose inputs still match. |
| `compile_study_plan()` | Freeze inputs, sequence, settings, requested outputs, and fingerprints. |
| `claim_job_and_slot()` | Atomically claim queued work and reserve an available solver slot and budget. |
| `open_working_model()` | Open a verified working copy with the dependencies required by the revision. Preserve the best model before edits. |
| `execute_study_step()` | Select the correct context, apply verified variables with safe wrappers, read back critical settings, invoke a documented calculation, and capture diagnostics. |
| `capture_step_results()` | Read all required outputs immediately after the producing calculation, before another step changes model state. |
| `evaluate_requirements()` | Evaluate thresholds, bands, objectives, time/region aggregations, and missing evidence with defined units. |
| `commit_run_results()` | Persist results and artifacts, reconcile history by stable ID, then publish completion. |
| `recover_interrupted_jobs()` | Recover captured outputs, reconcile incomplete writes, and report uncertain solve outcomes without automatic duplicate solves. |

## Registry and study implementation

Each registration declares its identity, relevant versions, machine/configuration conditions, inputs, prerequisites, native operations, outputs, invalidation rules, and reference evidence. Use declarative mappings for simple bindings and small Python handlers for custom sequences.

Track three evidence levels. **Documented** means a relevant source describes the operation. **Observed** means this installation and model exposed it. **Verified** means a reference study produced a checked engineering result. Reading a parameter successfully does not establish that changing it affects the intended calculation.

| Study sequence | What to implement and verify |
|---|---|
| Electromagnetic operating point | Test two materially different configurations. Bind verified speed, control convention, and family-specific excitation. Check native and derived quantities against reference results. |
| Standalone thermal steady state | Accept losses, cooling boundaries, and ambient conditions. Check a maximum temperature without requiring torque or a geometry search. |
| Lab map or operating envelope | Build or reuse the correct Lab model. Preserve axes, units, operating mode, and full data artifacts. |
| Duty cycle to thermal transient | Calculate losses, transfer the appropriate data to Thermal, run the transient, and capture the temperature trace. |
| Rotor stress | Resolve material and region prerequisites, run an applicable overspeed case, and extract a region-scoped stress or safety factor. |
| Specialist workflows | Extend winding, harmonics, forces, adaptive geometry, sensitivity, and exports as actual projects and reference cases justify them. |

## Implementation phases and exit criteria

1. **Inventory.** Record target versions, templates, reference models, model dependencies, available parameter metadata, and licence evidence. Mark unknowns. Deliver the first coverage matrix with reference cases and known gaps.
2. **Extract a portable core.** Introduce explicit workspace and project context, legacy spec reading, plain wiki lookup, and the basic domain types. Test a fixed design without search bounds. Launch from an unrelated directory and load two projects without an LLM key.
3. **Publish read-only discovery.** Add a lightweight SDK entry point and discovery tools. Provide client examples alongside existing documentation and FreeCAD entries. Verify protocol initialization, tool discovery, model selection, and error reporting. Record actual client tests separately from SDK tests.
4. **Implement inspection and revisioning.** Own sessions, isolate copies, validate changes, read back effective settings, and record child revisions. Reopen the child and independently verify the parent model fingerprint and relevant dependencies.
5. **Deliver one deterministic study.** Add the registry, planner, EMag executor, extractor, and versioned requirement evaluator. Check locked settings and operating point, solve once, capture, score, and commit. Compare two configurations against reference results and record explicit tolerances. Missing speed or ambiguous current must produce actionable diagnostics.
6. **Coordinate durable execution.** Implement jobs, idempotency, shared solver ownership, budget reservations, cancellation, and restart reconciliation. Exercise two clients, client disconnect, duplicate request, ledger write failure, and worker interruption with a fake backend first. Verify licensed behavior separately.
7. **Deliver multiphysics.** Add standalone Thermal, Lab build tracking, duty cycle, loss transfer, and thermal transient extraction. Test artifact reuse and invalidation after a relevant model change.
8. **Add optimization.** Implement mixed variable types, project objectives, constraints, seeded design generation, cost budgets, and resume from committed candidates. Verify a temperature- or efficiency-driven search and correct recovery halfway through.
9. **Expand coverage and package.** Add verified family/study cells, clean installation checks, client configuration examples, and specialist workflows. Add authenticated remote access when required. Publish verified combinations and unresolved gaps.

An engineering preview follows phase 5. Cross-harness execution is ready after phase 6 and the real client checks. A multiphysics release follows phase 7.

## Verification strategy

- **Core tests** cover explicit project selection, legacy specs, missing units and operating conditions, cross-parameter constraints, integer and material choices, unsupported metrics, power-flow conventions, and upper-limit requirements.
- **Fake-worker tests** cover duplicate requests, interrupted jobs, invalidated artifacts, queued and running cancellation, baseline preservation, two clients, partial persistence, and resume without spending licence time.
- **Licensed reference tests** pin template, version, model fingerprint, settings, reference output, comparison method, tolerance, and actual result. A script that prints success verifies subprocess plumbing only.
- **Harness tests** use Codex, Claude Code, and OpenCode against the same server. Start a run from one, close it, and retrieve exactly one result and one matching history entry from another.
- **Engineering acceptance case** asks whether a motor can complete a duty cycle within its winding-temperature limit. Identify the model and channel, discover required operating and cooling inputs, explain build reuse, capture loss data, then return the full trace, peak temperature, time of peak, and margin. Compare with a cooling revision and identify changed inputs and reused artifacts.

## Reference material

- Verify installation-specific method names and controls against the [official PyMotorCAD documentation](https://motorcad.docs.pyansys.com/) and the repo's [parameter database](../workspace/wiki/motorcad/parameter_database/index.md).
- For Lab build dependencies, duty cycle, generator operation, current conventions, and export, consult the [Lab API](https://motorcad.docs.pyansys.com/version/stable/methods/_autogen_Lab.html) and [efficiency-map interface](https://motorcad.docs.pyansys.com/version/stable/methods/_autosummary_Lab/ansys.motorcad.core.motorcad_methods.MotorCAD.export_concept_ev_model.html).
- For extracting non-scalar evidence, consult the [graphs API](https://motorcad.docs.pyansys.com/version/stable/methods/_autogen_Graphs.html) and [mechanical stress example](https://motorcad.docs.pyansys.com/version/stable/examples/internal_scripting/mechanical_stress.html).
- For transport and clients, use the [official Python SDK](https://github.com/modelcontextprotocol/python-sdk), [transport specification](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports), [Codex MCP guide](https://developers.openai.com/codex/mcp/), [Claude Code MCP guide](https://code.claude.com/docs/en/mcp), and [OpenCode MCP guide](https://opencode.ai/docs/mcp-servers/).

## Copy-ready implementation agent prompt

```text
Work in D:\SRM\Agent. Implement the general Motor-CAD MCP described in docs/motorcad-mcp-implementation-handoff.md. Read the repository's AGENTS.md, its referenced instructions, and the handoff before editing. The handoff is the current design. Verify its assumptions against the checkout and target installation.

Begin with the inventory and read-only discovery milestone. Map the existing code, dependencies, project data, parameter catalogue, and available reference cases. Deliver an executable motorcad-mcp stdio server that can list projects and models and look up verified parameter metadata from an explicit workspace. Exercise it through an MCP client from outside the repository, without an LLM key or licensed solve. Then proceed through the remaining implementation phases in dependency order, keeping each milestone runnable.

Use explicit model revisions, typed quantities, configuration-specific study schemas, and a shared durable worker. Preserve existing projects, CLI behavior, model baselines, and ledger history. Resolve exact Motor-CAD names and version applicability before writing solver bindings. Validate the effective design, keep native outputs and units, and capture each step's results before model mutation. Record unknown capabilities and unverified results explicitly.

Test core and worker behavior with a fake backend first. Verify licensed calculations separately on suitable reference models under the applicable repository and workstation policies. Keep working on independent milestones if a licence, template, or real client is unavailable. For each milestone report the files changed, commands and tests run, observed results, verified template/study/version combinations, and remaining blockers. Deliver working increments and evidence.
```
