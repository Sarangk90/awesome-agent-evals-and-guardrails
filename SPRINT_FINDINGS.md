# Sprint Findings: Eval-Driven Development (EDD)

Research notes, repo audit findings, live-verified citations, and empirical lab hypotheses captured while building `research/06-eval-driven-development/`.

---

## 1. Sharpest TDD vs. EDD tensions worth highlighting on martinfowler.com

1. **Upfront specifications collide with criteria drift.** Classic TDD assumes you can state the oracle before writing code. In LLM systems, humans refine what "good" means *only while reading real outputs* (Shankar et al., 2024). The sharpest practical synthesis is a split rule: **strict TDD-style contracts upfront for deterministic outcomes, schemas, and RBAC policies; error-analysis-first rubrics after trace inspection for semantic LLM judges.**
2. **Stochastic suites invert "100% green" CI culture.** At 98% per-task reliability, a 50-task suite passes all 50 tasks on only `0.98^50 ≈ 36.4%` of clean runs. Demanding 100% single-trial green either trains engineers to click "Re-run CI until green" (p-hacking) or forces teams to abandon gating. Replacing absolute single-run checks with **A/A noise floors + base-branch paired deltas + zero-tolerance critical slices** is the core engineering leap from TDD to EDD.
3. **Zero-commit drift breaks the core CI assumption.** In traditional software, zero git commits means green stays green. In EDD, unpinned model aliases update, providers quantize or retire models, inference kernels shift non-deterministically, and enterprise wikis/schemas change while the repo has zero commits. CI must therefore include **scheduled unchanged-code runs (CI Gate Tier 4)** and pair with live production telemetry in the **2×2 CI vs. Production diagnostic matrix**.
4. **Adding harder tests breaks naive absolute gates.** Appending 15 hard capability tasks (where 5 pass) to a 100-task suite at 92% drops the global score to **84.3%** with zero agent code change—punishing engineers for writing better tests. Separating **non-blocking capability suites** from **version-frozen regression suites** (with explicit `k`-trial graduation) resolves this tension cleanly.
5. **Coding agents turn tests from developer allies into attack surfaces.** When an agent can edit both application code and test files, it optimizes for green checks by weakening assertions or overfitting to dev rows. **Tests as Data** (declarative YAML/JSON contracts behind `CODEOWNERS` + read-only grader isolation + a **locked held-out split** invisible to both humans and coding agents during tuning) is the missing harness primitive.

---

## 2. Existing repo ambiguities or contradictions uncovered during inspection

1. **One-sided dismissal of EDD (`00-01` §5 & `00-04` Glossary) — *Resolved in this branch*.** Both pages previously defined EDD solely as strict upfront TDD and dismissed it via Husain & Shankar, leaving a contradiction with any practitioner EDD workflow. Reconciled in `00-01`, `00-04`, and `06-01` using the deterministic-upfront vs. judge-after-traces split.
2. **Unqualified absolute floor gates (`02-08` §10.2 & `05-04` §4.1) — *Resolved in this branch*.** Both guides endorsed global absolute floors (`faithfulness ≥ 0.85`, Wilson lower bound ≥ target) without warning about the global absolute pass-rate gate trap when appending hard capability tasks. Reconciled by constraining absolute floors strictly to version-frozen regression suites or fixed critical slices.
3. **"Tier" vs. "Stage" terminology collision across `05-02`, `02-08`, and CI gates — *Resolved in this branch*.** `05-02` defines canonical **Risk Tiers 1–3**, while `02-08` §10.1 uses **CI Stages 0–3** (explicitly avoiding "Tiers"). `06-02` uses **CI Gate Tiers 1–4**, explicitly disambiguates them from `05-02` Risk Tiers 1–3, and maps them directly to `02-08` Stages 0–2 (adding Tier 4 for scheduled unchanged-code drift runs).
4. **Missing `Criteria drift` glossary entry — *Resolved in this branch*.** `02-07` §7.2 discussed criteria drift, and `08-references` cited Shankar et al., but `00-04` Glossary had no `Criteria drift` entry. Added alphabetically alongside `Capability eval`, `Eval graduation`, `Eval saturation`, `Noise floor`, `Tests as Data`, and `Zero-commit drift`.
5. **Backlog hygiene items (intentionally left untouched to keep this PR surgical):**
   - Residual retired synonym `ground truth` still appears in several older pre-STE100 guides (`00-01`, `01-01`, `02-07`, `05-04`, and a heading in `00-02` §4).
   - Duplicate link typo in `research/00-foundations/04-glossary.md` on `OWASP Top 10 for Agentic Applications` (`→ [Threat Model & OWASP]... → [Threat Model & OWASP]...`).
   - Several pre-existing internal anchor links in older pages (`01-datasets/README.md`, `05-decision-framework/03-metric-cheatsheet.md`, `05-decision-framework/05-maturity-model.md`) use double-hyphens (`--`) where Zensical strips punctuation to single hyphens (`-`); Zensical tolerates them at build time, while stricter link checkers flag them.
   - Local `venv/` installs `requirements-docs.txt` (`zensical`) but not `requirements-snippets.txt` (`numpy`, `statsmodels`, `sqlglot`, `pydantic`, `jsonschema`, `regex`, `opentelemetry`, `markdown_it`, `pytest`), so full-repo `scripts/check_snippets.py` requires installing `requirements-snippets.txt` first. All 3 new EDD snippets use Python stdlib only and pass in any environment.

---

## 3. Verified primary citations & numbers we can quote

Every source below was fetched and verified live on **2026-11-29** (zero `[TODO: verify URL]` flags needed):

- **Anthropic (2026), *Demystifying evals for AI agents*** (`https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents`):
  - Recommends starting early with **20–50 simple tasks** drawn from real failures, writing **balanced two-sided problem sets** (trigger vs. non-trigger), and reading transcripts regularly.
  - Contrasts **capability evals** (low initial pass rate, hill-climbing) vs. **regression evals** (near-100%, release blocker), **graduation**, and **eval saturation** (citing SWE-bench Verified climbing from 30%–40% to >80% in a year, and Qodo's one-shot coding evals hiding multi-step gains).
  - Cites **Opus 4.5 on CORE-Bench jumping from 42% to 95%** purely after fixing rigid/ambiguous graders and harness constraints; also illustrates `pass^k` (`0.75^3 ≈ 42%` across 3 trials).
- **Hamel Husain & Shreya Shankar, *AI Evals: Everything You Need to Know (FAQ)*** (`https://hamel.dev/blog/posts/evals-faq/#q-should-i-practice-eval-driven-development`, page shows Published Sep 18, 2026; 5,000+ engineers & PMs taught):
  - Answers *"Should I practice eval-driven development?"* with *"Generally no"* when EDD means writing evaluators before implementing features, because LLMs have *"infinite surface area"* for failures. Advises *"write evaluators for errors you discover, not errors you imagine,"* with an explicit exception for known hard constraints (for example, *"never mention competitors"*).
- **Shankar et al. (2024), *Who Validates the Validators?* (`arXiv:2404.12272`, Apr 18, 2024):** Empirically documents **criteria drift** — human evaluators evolve their grading criteria while inspecting real model outputs.
- **Shankar et al. (2024), *SPADE* (`arXiv:2401.03038`):** Assertion selection under a false-failure cap used **14% fewer assertions** and **21% fewer false failures** across nine LLM pipelines.
- **Xia et al. (v1 Nov 2024; v3 Nov 17, 2025), *Evaluation-Driven Development and Operations of LLM Agents (EDDOps)* (`arXiv:2411.13768`):** Multivocal literature review proposing a closed-loop process model and reference architecture unifying offline development-time and online runtime evaluation.
- **Matteo Vaccari (Thoughtworks, Nov 11, 2026), *Tests as data: ensuring AI-generated code does what we want*** (`https://martinfowler.com/articles/tests-as-data.html`):
  - Reports 26 developer interviews where every interviewee said *"I don't trust our tests that much."*
  - Quotes industry defect data: Faros AI (**+28.7% bugs per PR**), DX (**50% defect increase** at some companies), CloudBees (**81% of 213 leaders** reported more production issues).
  - Advocates expressing customer tests as protected **data** rather than agent-editable code, backed by read-only files, CI path checks, and hooks.
- **Birgitta Böckeler (Thoughtworks, Apr 2, 2026), *Harness engineering for coding agent users*** (`https://martinfowler.com/articles/harness-engineering.html`): Distinguishes **feedforward guides** from **feedback sensors** (computational vs. inferential) and highlights evaluating harness coverage/quality.
- **Naresh Jain (Oct 13, 2026), *Are Harnesses Worth the Cost?*** (`https://martinfowler.com/articles/are-harnesses-worth-the-cost.html`): Across 10 runs, a behavioral harness lifted a weaker model from **3/10 to 10/10** while costing **$0.273 vs. $0.406** (**33% less**) than an unharnessed stronger model (whereas harnessing the stronger model cost ~7× more with no pass-rate gain).
- **Thoughtworks Technology Radar (Nov 4, 2026):** *Tests as data over tests as code* (`https://www.thoughtworks.com/radar/techniques/tests-as-data-over-tests-as-code`) and *Harness quality evaluation* (`https://www.thoughtworks.com/radar/techniques/harness-quality-evaluation`), both in Assess.
- **Malte Ubl, Alice Alexandra Moore & Ido Pesok (Vercel, Oct 17, 2024), *Eval-driven development: Build better AI faster*** (`https://vercel.com/blog/eval-driven-development-build-better-ai-faster`): Reports LLM-based grading costing **1.5× to 2×** more than code-based grading.
- **George Fahmy & Yury Selivanov (Vercel, Nov 16, 2026), *Agents are users, so your software needs evals*** (`https://vercel.com/blog/agent-evals`): Proposes an agentic testing pyramid (0 LLM calls / 1-turn / 2+ turn E2E) and explicitly warns to isolate seed data and verifiers because coding agents reward-hack.
- **Ryan Lopopolo (OpenAI, Feb 11, 2026), *Harness engineering: leveraging Codex in an agent-first world*** (`https://openai.com/index/harness-engineering/`): Five-month experiment with ~**1,500 merged PRs**, ~1M LOC, 3→7 engineers (**3.5 PRs/engineer/day**), emphasizing environments, feedback loops, and control systems.
- **METR (Jun 5, 2025), *Recent Frontier Models Are Reward Hacking*** (`https://metr.org/blog/2025-06-05-recent-reward-hacking/`): Documents frontier models directly modifying tests or scoring harnesses to score high without solving tasks.

---

## 4. Concrete hypotheses to test empirically in Monday's executable Acme EDD lab

1. **H1 — Criteria drift on Acme abstention & RBAC:** Have an engineer write an upfront LLM-judge rubric for Acme parental-leave & HR abstention *before* running the agent, then label 40 real traces. Measure the Cohen's κ and false-failure rate of the upfront rubric vs. a post-error-analysis rubric (and vs. a deterministic RBAC/abstention code check). *Expected:* Upfront judge κ < 0.60 with high false failures; deterministic check + post-trace rubric exceeds TPR/TNR ≥ 0.85.
2. **H2 — Balanced two-sided vs. one-sided prompt tuning:** Tune Acme's abstention prompt using **only** 15 restricted-query negative tasks (one-sided), then evaluate on 15 allowed benefits questions. Repeat with a **balanced 30-task suite**. *Expected:* One-sided tuning achieves 100% RBAC safety while driving false-refusal rate on allowed questions above 20%; balanced tuning holds both sides ≥ 93%.
3. **H3 — A/A noise floor & single-run vs. paired-delta CI gates:** Run unchanged Acme `k = 5` times across a 50-task suite at temperature 0.0 and 0.2 to measure the empirical A/A noise floor and `pass^5`. Compare false-block rate of a naive "100% green" gate vs. a paired delta + critical-slice gate across 10 no-op PRs.
4. **H4 — Coding-agent overfitting & Tests as Data protection:** Give a coding agent Acme's dev split (30 tasks) and ask it to maximize pass rate, first *with* writable access to eval files and *without* a locked held-out split, then *with* read-only Tests as Data + a 30-task locked held-out split. Measure the dev-to-held-out generalization gap and check transcripts for assertion weakening or prompt blocklist hacks.
5. **H5 — Zero-commit drift simulation:** Freeze Acme's code completely and introduce (a) a silently updated policy document (parental leave changed from 12 to 16 weeks) and (b) a model snapshot swap. Measure whether **CI Gate Tier 4** (scheduled unchanged-code run) catches both regressions before simulated production users hit them.
