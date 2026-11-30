# Roadmap

> **TL;DR**
>
> - **This repo is a reference guide with verified snippets.** It is not a runnable course. Every `python` block runs in CI, and CI verifies all internal page and `#anchor` links.
> - **Phases 1–3 and Wave 1 (hygiene & sync) are done.** Misleading snippets are fixed, snippets and link/anchor checks run in CI, EDD is added, and retired vocabulary/status links are cleaned up.
> - **Waves 2–4 expand beyond Agentic RAG.** The next waves declutter long reference chapters, add a Coding / PR Fix Agent parallel example, and close non-RAG agentic gaps.
> - **Re-check fast-moving pages every quarter.** Decision model evals, long-horizon evals, and tool status claims change quickly.

Last updated: November 30, 2026.

---

## Direction

In October 2026 we reviewed an outside improvement plan. It proposed turning the guide into a runnable course with fixtures, a trace viewer, and labs. We chose a narrower goal: keep the guide a reference, and make every snippet trustworthy. A course would add a second codebase to maintain, and its fixtures would teach mechanics rather than real results.

In November 2026 we audited the full repository for human learning and general agentic AI coverage (beyond Agentic RAG) and structured the remaining improvements into four waves.

---

## Done

| Phase | What changed |
|---|---|
| **1. Fix misleading snippets** | A missing score can no longer pass a gate. The ticket grader catches false success claims. Sampling keeps both selection records on overlap. Judge model selection no longer uses the `test` split. Hosted OpenAI Evals retirement tracked. |
| **2. Verify snippets in CI** | `scripts/check_snippets.py` runs every `python` block. The `Checks` workflow runs it and the strict docs build on every pull request. Rules are in [STYLE-GUIDE.md §5](./STYLE-GUIDE.md#5-code-snippets). |
| **3. Fill reference gaps & add EDD** | Added human handoff evals, check upkeep and retirement, whole-document tasks, language/locale review, eval validity checklist, decision model evals, long-horizon and research agent evals, and `06-eval-driven-development/`. |
| **Wave 1. Hygiene, link CI & sync** | Added `scripts/check_links.py` to CI for built-site internal pages and `#anchor` links. Removed root `SPRINT_FINDINGS.md`. Updated `zensical.toml` site description and OpenAI hosted Evals retirement status (retired November 30, 2026). Fixed glossary typo, clarified `03` reading order vs. file numbering, synced `05-decision-framework/` links to `02-09..11` and `06-01..02`, and replaced retired `ground truth` / `gold set` synonyms across `research/`. |

---

## Planned waves (Agentic AI depth & learning ergonomics)

| Wave | Scope |
|---|---|
| **Wave 2. Structural decluttering** | Assign single canonical owners for cross-cutting topics (stats in `02-08`, flywheel in `01-04`, injection containment in `04-03`/`04-05`, CI gates in `06-02`) and trim repeated prose. Tuck deep reference code and vendor inventories into collapsible `???` blocks (`pymdownx.details`). Split `04-guardrails/05-tool-and-action-guardrails.md` (tool gates, SQL, MCP/A2A, sandboxing) and `02-offline-evals/04-agent-tool-and-trajectory-evals.md` (tools/trajectories vs. multi-turn/simulation/handoffs). |
| **Wave 3. Core agentic AI gaps** | Introduce a **Coding / PR Fix Agent** parallel running example alongside Acme Internal Assistant across key chapters. Extend `05-01` and `05-02` decision trees to give full minimum eval and guardrail stacks for A6–A9 (coding, browser/computer-use, research, workflow). Add a canonical stateful agent-task schema, censored-run handling, VCR/replay & grader-isolation patterns (`02-09`), memory/state & multi-agent evals, long-horizon compaction/claim pipelines (`02-11`), and judge meta-evaluation workflows (`02-07`). |
| **Wave 4. Production agent ops, guardrails & EDD** | Add durable/async & multi-agent tracing plus coding/workflow implicit signals (`03-01..03`). Deepen autonomous background-agent guardrails, memory write-lifecycle, schema-pinned MCP approvals, approval-fatigue UX, and guardrail evaluation reporting (`04-*`). Add `06-03` (debugging failing evals, flaky quarantine, rubric refactoring, prompt/harness ablation). Update `07-*` with agent harnesses (Terminal-Bench/Harbor, SWE-bench, τ-bench, LangGraph/ADK/Strands), MCP gateways, sandbox comparisons (Docker/gVisor/E2B/Modal), and an eval ROI/budgeting rubric. |

---

## Re-check every quarter

These pages describe a field that changes monthly. Re-verify their sources, dates, and product facts.

- [ ] **Decision model evals** (`research/02-offline-evals/10-decision-model-evals.md`). Check new products, the Artificial Analysis Decision Index, and whether vendors now publish calibration metrics.
- [ ] **Long-horizon and research agent evals** (`research/02-offline-evals/11-long-horizon-and-research-agent-evals.md`). Many sources are 2025–2026 preprints. Check for peer-reviewed versions and new benchmarks.
- [ ] **Tool status tables** (`research/07-tooling-landscape/01-eval-and-observability-tools.md` and `02-guardrail-tools.md`). Re-verify October 2026 snapshot entries for ownership changes, releases, and retirements (OpenAI hosted Evals retired November 30, 2026).

---

## Small optional items

| Item | Why | Size |
|---|---|---|
| **Verify the 9 skipped snippets** | They need API keys, model downloads, PostgreSQL, or application code. Small fakes could let some of them run in CI. | Small each |
| **Optional Acme quickstart** | One runnable worked example (about 15 traces, a baseline and a candidate, and one report). Build only if readers ask for it. Measure its upkeep cost before you add more. | Medium |
| **Automated prompt-improvement recipe** | A bounded recipe: development-only optimization, manual review, and a frozen final test. | Small |
| **Delete the merged remote branch** | `fix/snippet-correctness` is merged into `main`. | Trivial |

**Not planned:** a trace-review UI, a multimodal document lab, and a shared-platform design guide. The guide already points to tools that do the first, and the other two need assets or scope that a reference guide does not have.
