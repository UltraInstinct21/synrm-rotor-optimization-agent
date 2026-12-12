# Parameter retrieval, research ingestion, and project memory

**Decision proposed.** Make the existing local RAG retriever the default for every Motor-CAD parameter lookup. Give the LLM-maintained wiki three responsibilities: ingest papers, connect evidence to engineering concepts, and preserve project history for future sessions. A design task can use both systems. For example, the wiki can explain why a previous rotor change was tried, and the retriever can identify the exact Motor-CAD field for the next run.

## What the benchmark established

We compared 299 queries against 12,998 parameter sheets. The discovery set contained 26 single-target paraphrases and six multi-target questions. The other cases were 140 exact names, 121 verbatim descriptions, and six unrelated questions. The relevance labels identify specific source sheets. These are authored queries, so the scores describe this benchmark rather than the distribution of live design requests.

| Result | Local vector RAG | Stock wiki | Qwen + wiki | DeepSeek Flash Free + wiki |
|---|---:|---:|---:|---:|
| Discovery recall, top 5 | 87.5% | 0% | 0% | 29.7% |
| Discovery questions with every target in the top 5 | 28/32 | 0/32 | 0/32 | 9/32 |
| Exact names found, top 5 | 140/140 | 132/140 | 130/140 | 132/140 |
| Verbatim descriptions found, top 5 | 119/121 | 2/121 | 1/121 | 4/121 |
| Unrelated questions returning no sheet | 0/6 | 0/6 | 1/6 | 6/6 |

DeepSeek selected a correct sheet first for all ten discovery questions where its shortlist contained one. The other 22 shortlists contained no labeled target. In a separate candidate-generation experiment, SQLite FTS5/BM25 over parameter names and descriptions, using both the question and DeepSeek’s saved rewrite, put **every requested sheet in the top ten for 31/32** questions. This measures candidate availability; end-to-end reranking of those new lists remains untested. Vector RAG already delivers a measured top-five result and requires no rewrite call. Ship that path first. The benchmark evaluated parameter retrieval only; it supplies no evidence for replacing wiki-based research or project recall. [Baseline metrics](../workspace/experiments/parameter_retrieval_eval/wiki_comparison/metrics.csv) · [DeepSeek metrics](../workspace/experiments/parameter_retrieval_eval/wiki_comparison/deepseek/metrics.csv) · [Shortlist experiment](../workspace/experiments/parameter_retrieval_eval/wiki_comparison/deepseek/shortlist_comparison.csv)

## Session reports and their purpose

| Evaluation | What to use it for | Report or results |
|---|---|---|
| Local RAG baseline | Set acceptance criteria for the new parameter tool. The report breaks down exact-name and descriptive queries, lists missed sheets, and records latency and behavior on unrelated questions. | [Ragas evaluation report](../workspace/experiments/parameter_retrieval_eval/report.md) |
| Vector RAG, stock wiki, and Qwen-assisted wiki | Choose the default search route. The paired comparison uses the same questions and reference sheets for all three methods. Its candidate audit explains why Qwen could not recover the missing targets. | [Head-to-head comparison report](../workspace/experiments/parameter_retrieval_eval/wiki_comparison/report.md) |
| DeepSeek Flash Free with wiki search | Assess how much a different LLM improves query rewriting and ranking with the existing wiki tool. Use the per-query scores to distinguish finding one requested sheet from finding all of them. | [Metrics by cutoff](../workspace/experiments/parameter_retrieval_eval/wiki_comparison/deepseek/metrics.csv) · [Per-query scores](../workspace/experiments/parameter_retrieval_eval/wiki_comparison/deepseek/per_query.csv) |
| Parameter-sheet shortlist experiment | Decide whether to trial SQLite FTS5/BM25 alongside vector retrieval. The experiment measures which target sheets reach the candidate list before an LLM ranks them. A fresh ranking run is needed to measure final answer quality. | [Per-query shortlist comparison](../workspace/experiments/parameter_retrieval_eval/wiki_comparison/deepseek/shortlist_comparison.csv) |

## Where the agent needs to change

| Current behavior in the repository | Proposed change |
|---|---|
| The main prompt directs exact names to general wiki search, mentions parameter-scoped RAG for descriptions, and recommends a generic batch lookup. The motor explorer receives the wiki tool. | Register one explicit read-only parameter search tool for both agents. Route exact names, descriptions, units, and parameter batches through it. Keep generic wiki search for engineering knowledge. Update the prompt, explorer instructions, batch defaults for parameter callers, and unknown-variable recovery hint together. [Agent factory](../src/agent/factory.py) · [Batch tools](../src/tools/batch_tools.py) · [Execution hints](../src/tools/execution.py) |
| Parameter-scoped wiki search already calls the local BGE-small-en-v1.5 / sqlite-vec retriever. Its exact-name shortcut and per-parameter records already exist. | Wrap the existing search function and retain the parameter-scoped wiki call as a compatibility entry point. Both should return the same records and source paths. Install the existing optional dependency and build the index before enabling the route. Rebuild it when parameter sheets change. [Retriever](../src/parameter_search.py) · [Wiki tool](../src/tools/wiki/wiki_tool.py) · [Setup](../README.md) |
| Repository instructions still direct unverified variable names to the wiki. Research collection scans Markdown and returns excerpts for synthesis. The research report can recommend wiki updates. | Align the parameter instructions with the tool contract. Keep research synthesis for questions across sources and add an explicit ingestion workflow that actually persists cited paper and concept updates. [Agent instructions](../AGENTS.md) · [Wiki policy](../workspace/AGENTS.md) · [Context collection](../src/research/nodes/collect_context.py) · [Report synthesis](../src/research/nodes/synthesize_research_report.py) |
| The wiki tool combines reading and writing, including whole-page replacement. The explorer is described as read-only but receives this same tool. Thread checkpoints and project files serve different persistence needs. | Give the explorer read-only access to the wiki. Give the main agent or wiki maintainer a scoped writer for research, concepts, and project notes. Preserve raw sources and parameter sheets from routine wiki writes and serialize updates to the same note. [Wiki writer](../src/tools/wiki/wiki_tool.py) · [Explorer registration](../src/agent/factory.py) · [CLI checkpointer](../apps/cli/main.py) |

## How each workflow should behave

### Looking up a parameter

For an exact identifier, return the canonical record immediately. For an engineering description, retrieve five candidate sheets with exact names, descriptions, units, input/output flags, and source paths. Preserve punctuation and use the returned page path when reading the sheet. Before generating a simulation script, check that the selected sheet supports the requested role and units. Treat a missing unit or unsupported match as unresolved. Vector search returned suggestions for every unrelated control, so a nonempty result alone cannot verify a variable. If the index is unavailable, surface the build command and allow an explicitly identified exact-sheet lookup where available. Keep spec validation, locked inputs, and result scoring on their existing execution paths. [Parameter implementation](../src/parameter_search.py) · [Project configuration](../src/config/projects.py)

### Ingesting a paper and matching concepts

Start from the immutable raw paper. Create or update one paper page with its raw path, citation, machine context, assumptions, methods, reported metrics, and limitations. Anchor technical claims to a page, equation, figure, or table. Search existing concept pages using the paper’s terminology and synonyms, inspect the candidate pages, and link or update the page whose definition and assumptions fit. Create a concept page only for a genuinely distinct concept. Preserve disagreements between sources and label inferred relationships.

For example, a paper discussing torque ripple should link to the existing torque-ripple concept where appropriate. If it also suggests a Motor-CAD output, verify the exact identifier through parameter RAG before recording that mapping. Use a stable paper identity such as DOI or source fingerprint so ingesting the same paper twice updates its page without duplicating claims. Refresh the wiki index and invalidate relevant search or synthesis caches after publishing. [Wiki structure and evidence rules](../workspace/AGENTS.md) · [Research tool cache](../src/tools/research/research_tool.py)

### Remembering project work across sessions

Resolve the active project using the existing project resolver. Store durable narrative notes under the proposed wiki path `workspace/wiki/projects/<slug>/`. After a meaningful run, decision, or failure, record the date, action, observed outcome, evidence link, interpretation, and next question. Include the model or operating point when it affects interpretation. Link a simulation observation to the underlying project ledger entry or artifact; label an untested explanation as a hypothesis. Use stable run or decision references so retries update the same note.

On a later session, a question such as “Why did we stop changing that geometry?” should first retrieve notes for the active slug and follow the cited evidence. Read current targets and bounds from the active spec, and scores and pass/fail from the ledger. A note can explain an earlier decision even after the spec has changed. Cross-project recall should identify the source project explicitly. Keep conversation checkpoints for conversational continuity and promote only reusable findings into durable notes. [Project resolver](../src/config/projects.py) · [Ledger](../src/motor/ledger.py) · [Runtime](../src/agent/runtime.py)

## Rollout and acceptance

1. **Switch parameter routing first.** Exercise single-name, batch, descriptive, and missing-index requests through the main agent and explorer. Confirm that both use the same parameter records and that the normal script-generation path cites the resolved sheet. Replay the frozen benchmark against the new entry point; compare with 140/140 exact-name hits and 28/32 complete discovery results at five.
2. **Add paper and concept writes.** Ingest one representative paper twice. Check that the raw file is unchanged, the same paper page is updated, an existing concept is reused where appropriate, and each sampled engineering claim resolves to its source.
3. **Add project-note capture and recall.** Record a decision linked to a real project artifact. Start a fresh session, retrieve the decision and its evidence, then switch projects and verify that the first project’s decision is not attributed to the second.
4. **Evaluate enhancements separately.** Test BM25 plus vector candidates and any LLM abstention or reranking step on fresh paraphrases, ambiguous units, near-neighbor parameters, and unrelated questions. Compare end-to-end recall, unsupported selections, latency, and model calls before changing the default.

The first implementation milestone requires a routing change and an index deployment. Paper ingestion and project memory can then ship independently, with their own evidence and persistence tests.
