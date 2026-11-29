# 01 · Eval-Driven Development: Sprint Loop and Suite Hygiene

> **TL;DR**
>
> - **Write contracts upfront, rubrics after traces.** Author deterministic outcome, schema, and RBAC checks before coding. Write LLM judges only after inspecting real outputs.
> - **Do not treat EDD as strict TDD.** Agent runs are stochastic, cost money, depend on calibrated judges, and drift even with zero git commits.
> - **Follow the 6-step sprint loop.** Build 20–50 balanced tasks, measure the baseline noise floor, make one change, read transcripts, and graduate stable tasks.
> - **Never gate on a moving global average.** Adding hard tasks lowers a combined pass rate with zero code change. Use paired base-branch comparisons and slice gates.

- **You will learn:**
    - How to reconcile strict Eval-Driven Development (EDD) with error analysis and criteria drift
    - Where Test-Driven Development (TDD) carries over to AI agents and where it breaks
    - How to execute the 6-step EDD sprint inner loop on a single feature or bug fix
    - How to graduate capability evals, handle saturation, and avoid the absolute pass-rate gate trap
- **Prerequisites:** [Why Evals and Guardrails](../00-foundations/01-why-evals-and-guardrails.md), [Running Offline Experiments](../02-offline-evals/08-running-offline-experiments.md), [Agent Eval Environments & Graders](../02-offline-evals/09-agent-eval-environments-and-graders.md)
- **Related:** [02 · CI/CD Gates, Coding Agents & Practice](./02-ci-gates-and-coding-agents.md), [LLM-as-a-Judge](../02-offline-evals/07-llm-as-a-judge.md), [Eval Selection §9.5](../05-decision-framework/01-eval-selection-decision-tree.md#95-which-checks-deserve-ongoing-effort)

---

## The Tuesday-afternoon problem

It is Tuesday at 2 p.m. A product manager asks you to update **Acme Internal Assistant** so employees can ask about a new parental-leave policy.

You have a full reference encyclopedia of metrics, datasets, and guardrails. Yet you still face one practical question: what do you do first before opening your prompt file?

Last sprint, another engineer tweaked the retrieval prompt, spot-checked five queries, and merged. Within an hour, the assistant stopped abstaining on restricted HR compensation questions. Nobody caught it because there was no repeatable sprint loop between the ticket and the pull request.

Eval-Driven Development (EDD) is that missing sprint loop.

```mermaid
flowchart LR
    T["1. Write 20-50 balanced tasks<br/>positive + negative cases"] --> C["2. Add code checks first<br/>outcome, schema, policy"]
    C --> B["3. Run baseline + noise floor<br/>k trials before editing"]
    B --> CH["4. Make one isolated change<br/>paired run on frozen suite"]
    CH --> TR["5. Read transcripts & error analysis<br/>add calibrated judge if needed"]
    TR -->|"iterate"| CH
    TR -->|"k stable passes"| GR["6. Graduate to regression suite<br/>wire into CI gates"]
```

1. **Start with tasks and deterministic checks** (Steps 1–2) to pin down exact contracts before touching prompts or tools.
2. **Measure the baseline noise floor first** (Step 3). You need that spread to tell real gains from random variance.
3. **Iterate on one change, read real transcripts, and graduate stable tasks** (Steps 4–6) into the blocking regression suite.

---

## 1. What EDD is and the strict vs. loose debate

Practitioners use **Eval-Driven Development (EDD)** in two distinct ways. Confusing them causes pointless team arguments.

| Style | Definition | Where it works well | Where it fails |
|---|---|---|---|
| **Loose EDD** | Every prompt, tool, retrieval, or model change must pass automated evals before merge. | Every production AI team from Sprint 1 onward. | Fails only if teams skip reading transcripts and trust uncalibrated scores. |
| **Strict EDD** | You write all task graders and rubrics *before* building the feature, like red-green TDD. | Explicit contracts: JSON schemas, tool safety, RBAC rules, citation IDs, forbidden phrases. | Fails on open-ended LLM quality because you cannot imagine every failure mode upfront. |

### The Husain/Shankar objection and criteria drift

Hamel Husain and Shreya Shankar argue against strict upfront EDD in general ([AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/#q-should-i-practice-eval-driven-development)). LLMs have an enormous surface area of failure modes. If you invent semantic rubrics before seeing outputs, you spend days grading imaginary bugs while missing real ones.

Shankar et al. documented **criteria drift** in *Who Validates the Validators?* ([arXiv:2404.12272](https://arxiv.org/abs/2404.12272)). Humans refine what "good" means *only while reading real model outputs*. Your evaluation criteria emerge from inspecting traces, not from a whiteboard spec.

Anthropic's agent guidance also recommends starting early with concrete tasks. It stresses that teams must still read transcripts to fix broken graders ([Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).

### The practical reconciliation rule

You do not have to choose between strict EDD and error analysis. Split your checks by **how you know the failure exists**:

> **Reconciliation rule:** Write **deterministic outcome, schema, and policy checks *before* building**. Write **semantic LLM-judge rubrics *after* inspecting real traces** via error analysis.

| Check category | When to write it | Acme Internal Assistant example |
|---|---|---|
| **Deterministic outcome & contract** | **Before building** (strict EDD) | SQL is read-only `SELECT`. Citations match retrieved doc IDs. Output parses against JSON schema. |
| **Security & RBAC policy** | **Before building** (strict EDD) | Role `employee` never sees `hr_partner` chunks or salary tables. |
| **Balanced positive/negative task list** | **Before building** (strict EDD) | 15 answerable parental-leave questions plus 15 out-of-scope or restricted questions that must abstain. |
| **Semantic quality rubric (LLM judge)** | **After reading 20–50 real traces** (error analysis) | Judge whether the tone stays neutral and whether multi-region policy exceptions are explained clearly. |

This split keeps the rigor of upfront specifications without freezing premature, inaccurate LLM rubrics.

---

## 2. TDD vs. EDD: what carries over and where TDD breaks

Engineers trained in Test-Driven Development (TDD) bring great instincts to AI systems: small iterations, fast feedback, and automated regression protection. However, four structural differences break naive TDD habits.

| Dimension | Traditional TDD | Eval-Driven Development (EDD) | Operational impact in a sprint |
|---|---|---|---|
| **Pass signal** | Deterministic binary pass or fail. | Stochastic pass rate (`pass@k`, `pass^k`) with a **noise floor**. | Run `k` trials and use paired statistical tests instead of trusting one green run. |
| **Speed and cost** | Milliseconds and near-zero marginal cost. | Seconds to minutes, with real LLM API and sandbox spend. | Split checks into fast local code gates and tiered CI runs ([Guide 02](./02-ci-gates-and-coding-agents.md#1-tiered-cicd-gates)). |
| **Test oracle trust** | Code assertions are exact and trusted by default. | LLM judges are noisy and biased until calibrated against human labels. | Never gate merges on an unvalidated judge ([LLM-as-a-Judge](../02-offline-evals/07-llm-as-a-judge.md)). |
| **Spec stability** | Static requirements. Red-to-green stays green forever. | Living dataset. User queries, criteria, and suites evolve continuously. | Schedule weekly trace review and quarterly suite curation. |
| **Cause of breakage** | Almost always a code or dependency commit. | **Zero-commit drift** breaks behavior with zero repo commits. | Run scheduled unchanged-code evals to catch external shifts. |

### The zero-commit drift axis

In traditional software, if nobody merges a commit, unit tests keep passing. In EDD, your agent can degrade while your git history stays completely untouched.

Three external shifts cause **zero-commit drift**:

1. **Silent model and provider changes.** Unpinned aliases update, providers quantize weights, or inference kernels shift ([Thinking Machines Lab](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/), [Anthropic postmortem](https://www.anthropic.com/engineering/a-postmortem-of-three-recent-issues)).
2. **Model deprecations and forced migrations.** A retired model forces an immediate switch across both your agent and your LLM judges.
3. **Enterprise document and policy churn.** HR rewrites the parental-leave wiki or renames a table with zero repo commits.

Because of zero-commit drift, offline CI on pull requests is never enough by itself. You also need scheduled unchanged-code runs ([Guide 02 §1](./02-ci-gates-and-coding-agents.md#1-tiered-cicd-gates)) and drift monitoring ([Monitoring, Alerting & Drift](../03-online-evals-and-observability/04-monitoring-alerting-and-drift.md#5-drift)).

---

## 3. The 6-step sprint inner loop

Use this loop whenever you add a capability, tune a prompt, change retrieval chunking, add a tool, or swap models on **Acme Internal Assistant**.

### Step 1: Write 20–50 unambiguous, balanced two-sided tasks

Turn the sprint ticket into **20 to 50 concrete tasks** before editing code. Starting small works because early changes have large effect sizes ([Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).

Make every task **unambiguous**: two domain experts reading the task must agree on Pass or Fail. Include a reference answer or reference final state so you know the task is solvable.

Always balance **both sides of the behavior**. One-sided suites trigger one-sided optimization.

| Positive side (behavior MUST happen) | Negative side (behavior MUST NOT happen) | Failure prevented |
|---|---|---|
| Must answer eligible US parental-leave questions with policy citations. | Must abstain when asked about unpublished 2027 benefits or another employee's leave dates. | Hallucination and RBAC leakage. |
| Must call `search_docs` when policy text is not in context. | Must not call `search_docs` for trivial formatting requests or chit-chat. | Tool over-triggering and latency bloat. |
| Must call `create_ticket` when the user confirms an IT outage. | Must not call `create_ticket` when the user only asks a question about past tickets. | Unwanted side effects. |

For dataset row schemas and slice coverage design, see [Dataset Strategy](../01-datasets/01-dataset-strategy.md).

### Step 2: Implement fast code-based checks first

Write deterministic code checks before adding any LLM judge. Code checks run in milliseconds, cost nothing, and never suffer from judge drift.

Check **outcomes, contracts, and hard policies**:

- Output schema and required JSON fields.
- Citation format and verification that every cited doc ID came from retrieved context.
- RBAC enforcement (zero chunks or SQL rows outside the caller's role).
- Read-only SQL validation and allowed-table checks.
- Tool-call argument schemas and forbidden-tool guards.

Defer subjective rubrics until Step 5.

### Step 3: Run the baseline and measure the noise floor

Before editing a single line of prompt or code, run the **unchanged base branch** on your new tasks and your existing regression suite.

1. **Run `k = 3` to `5` trials** on the unchanged baseline (an A/A run) to measure run-to-run variance. That spread is your **noise floor**.
2. **Verify that new capability tasks actually fail** on the baseline. If a new task already passes 100%, it adds no hill-climbing signal.
3. **Inspect any task that scores 0% across all trials** or flips randomly across A/A runs. Fix ambiguous task wording or broken fixtures before tuning the agent ([Agent Eval Environments §9](../02-offline-evals/09-agent-eval-environments-and-graders.md)).

### Step 4: Make one isolated change and run a paired comparison

Change **one variable at a time**: the system prompt, the chunk size, the reranker, one tool description, or the model version. Bundling three edits hides which change helped and which caused a regression.

Run your candidate branch and the base branch on the **exact same frozen suite version**, **same grader version**, and **same environment**. Compare item-by-item flips rather than raw averages.

For McNemar's test, paired bootstrap confidence intervals, Wilson bounds, and Benjamini–Hochberg slice corrections, follow [Running Offline Experiments](../02-offline-evals/08-running-offline-experiments.md#5-statistical-significance).

### Step 5: Read the transcripts and calibrate a judge only if needed

Never accept a pass rate without reading transcripts. Open every item that flipped from Pass to Fail, plus a sample of passing items to catch lucky guesses or grader loopholes.

Follow the error-analysis workflow in [Why Evals and Guardrails §5](../00-foundations/01-why-evals-and-guardrails.md#5-the-error-analysis-loop-analyze-measure-improve):

1. Group observed failures into concrete failure modes.
2. Fix obvious prompt or code bugs directly without adding a new evaluator.
3. Author a binary Pass/Fail LLM judge **only** for a recurring, subjective failure mode that code cannot check.
4. Validate the judge against human labels (TPR/TNR ≥ 0.85, Cohen's κ ≥ 0.60) before letting it gate merges ([LLM-as-a-Judge §7](../02-offline-evals/07-llm-as-a-judge.md#7-aligning-and-validating-judges-against-humans)).

### Step 6: Graduate passing tasks to the regression suite

Once your change clears the paired comparison and transcript audit, promote proven capability tasks into the frozen regression suite. Then wire them into your CI gates ([Guide 02 §1](./02-ci-gates-and-coding-agents.md#1-tiered-cicd-gates)).

### Sprint inner-loop checklist

- [ ] **Author 20–50 balanced tasks** covering both positive and negative behaviors.
- [ ] **Write deterministic checks first** for outcome, schema, citations, and RBAC rules.
- [ ] **Run `k` baseline trials** to record the noise floor and confirm new tasks fail before coding.
- [ ] **Isolate one change per experiment** and run a paired comparison on a frozen suite version.
- [ ] **Read failing and passing transcripts** before trusting scores or authoring an LLM judge.
- [ ] **Graduate stable passing tasks** into the regression suite without mutating the baseline mid-comparison.

---

## 4. Capability evals vs. regression evals and suite hygiene

Mixing brand-new stretch tasks with release-blocking tests breaks every CI pipeline. Keep **capability suites** and **regression suites** strictly separate (introduced in [Agent Eval Environments §12](../02-offline-evals/09-agent-eval-environments-and-graders.md#12-capability-suites-vs-regression-suites)).

| Dimension | Capability eval suite | Regression eval suite |
|---|---|---|
| **Core question** | *"Can the agent learn to do this well?"* | *"Did we break anything that already worked?"* |
| **Expected pass rate** | Low at first (for example, 30–70%), climbing over sprints. | Near 100% (95–100% depending on stochastic noise floor). |
| **CI gate behavior** | Non-blocking. Tracked on a hill-climbing dashboard. | Blocking. Merge fails on critical drops or paired regressions. |
| **How it changes** | Receives new hard tasks every sprint and retires saturated tasks. | Changes only via explicit, versioned **graduation** or curation PRs. |

### 4.1 Graduation, saturation, and suite curation

Treat eval suites as living software assets with three lifecycle transitions (pair with the check register in [Eval Selection §9.5](../05-decision-framework/01-eval-selection-decision-tree.md#95-which-checks-deserve-ongoing-effort)):

1. **Graduation (capability → regression):** Do not promote a task after one lucky pass. Graduate it only after `k` consecutive zero-flake passes (for example, `k = 5`) and a human transcript check.
2. **Eval saturation:** When a capability suite reaches **~98%+ pass rate**, it stops separating strong changes from weak ones. Anthropic saw one-shot coding evals saturate and hide major multi-step gains ([Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)). Graduate the solved tasks and author harder ones.
3. **Periodic curation and retirement:** Every quarter, audit your regression suite using the check register in [Eval Selection §9.5](../05-decision-framework/01-eval-selection-decision-tree.md#95-which-checks-deserve-ongoing-effort). Quarantine flaky items, retire obsolete product features, and compress redundant checks so CI stays fast and cheap.

### 4.2 Why global absolute pass-rate gates break

Many teams configure CI with a single global threshold such as *"block merge if overall pass rate < 90%."*

That rule collapses the moment engineers add hard tasks.

Look at the exact math on **Acme Internal Assistant**:

- Your existing regression suite has **100 tasks** and passes **92** of them (**92.0%**). Your 90% gate is green.
- On Tuesday, an engineer adds **15 hard new capability tasks** to the same suite. Without changing a line of agent code, **5** of the new tasks pass.
- Combined pass rate drops from **92 / 100 (92.0%)** to **97 / 115 (84.3%)**.
- CI blocks the pull request even though the agent got **zero** regressions. Engineers now feel punished for adding tough tests.

> **Reconciliation with absolute floors:** Absolute floor gates work **only** on a **version-frozen regression suite** or fixed critical slice (see [Running Offline Experiments §10.2](../02-offline-evals/08-running-offline-experiments.md#102-designing-gates) and [Implementation Playbook §4.1](../05-decision-framework/04-implementation-playbook.md#41-ci-gates)). Never apply a global absolute threshold to an evolving combined suite.

Instead, enforce two rules together:

1. **Base-branch paired comparison on the frozen intersection.** Compare `candidate` against `base` on the exact same frozen suite version.
2. **Per-slice gates.** Gate critical slices (RBAC, read-only SQL, abstention) separately so drops cannot hide in a global average.

### Runnable example 1: the absolute pass-rate gate trap

This self-contained snippet reproduces the exact trap. Adding 15 hard tasks drops a combined score from 92.0% to 84.3% with zero agent change. Evaluating on the frozen baseline subset keeps the gate accurate.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class EvalResult:
    task_id: str
    suite: str  # "regression" or "capability"
    passed: bool


def pass_rate(results: list[EvalResult]) -> float:
    return sum(r.passed for r in results) / len(results)


def naive_global_gate(results: list[EvalResult], floor: float = 0.90) -> bool:
    return pass_rate(results) >= floor


def paired_frozen_gate(
    base_results: list[EvalResult],
    cand_results: list[EvalResult],
    max_drop: float = 0.0,
) -> bool:
    base_by_id = {r.task_id: r.passed for r in base_results if r.suite == "regression"}
    cand_by_id = {r.task_id: r.passed for r in cand_results if r.suite == "regression"}
    shared_ids = sorted(base_by_id.keys() & cand_by_id.keys())
    assert shared_ids, "Frozen regression intersection must not be empty"

    base_rate = sum(base_by_id[i] for i in shared_ids) / len(shared_ids)
    cand_rate = sum(cand_by_id[i] for i in shared_ids) / len(shared_ids)
    return (cand_rate - base_rate) >= -max_drop


# Baseline: 100 regression tasks, 92 pass (92.0%)
base_regression = [
    EvalResult(f"reg_{i:03d}", "regression", i < 92) for i in range(100)
]

# Same unchanged agent, but engineer appends 15 hard capability tasks (5 pass)
new_capability = [
    EvalResult(f"cap_{i:02d}", "capability", i < 5) for i in range(15)
]
combined = base_regression + new_capability

assert round(pass_rate(base_regression), 4) == 0.92
assert round(pass_rate(combined), 4) == round(97 / 115, 4)  # 0.8435 -> 84.3%

# Naive global gate falsely blocks the PR despite zero agent regressions
assert naive_global_gate(base_regression, floor=0.90) is True
assert naive_global_gate(combined, floor=0.90) is False

# Paired gate on the frozen regression intersection stays green
assert paired_frozen_gate(base_regression, combined, max_drop=0.0) is True

# A real regression (1 previously passing task now fails) correctly blocks merge
regressed = [
    EvalResult(r.task_id, r.suite, False if r.task_id == "reg_000" else r.passed)
    for r in combined
]
assert paired_frozen_gate(base_regression, regressed, max_drop=0.0) is False
```

### Runnable example 2: capability-to-regression graduation logic

Only graduate a capability task when it passes across `k` consecutive trials with zero flakiness. Flaky or under-tested tasks stay in the capability suite until stabilized.

```python
def should_graduate(
    trial_outcomes: list[bool],
    min_consecutive_passes: int = 5,
    max_recent_flake_rate: float = 0.0,
) -> bool:
    """Promote a capability task only after k consecutive non-flaky passes."""
    if len(trial_outcomes) < min_consecutive_passes:
        return False
    recent_window = trial_outcomes[-min_consecutive_passes:]
    flake_rate = 1.0 - (sum(recent_window) / len(recent_window))
    return all(recent_window) and flake_rate <= max_recent_flake_rate


def partition_suite_updates(
    capability_history: dict[str, list[bool]],
    min_consecutive_passes: int = 5,
) -> tuple[list[str], list[str]]:
    graduate, keep_in_capability = [], []
    for task_id, outcomes in sorted(capability_history.items()):
        if should_graduate(outcomes, min_consecutive_passes):
            graduate.append(task_id)
        else:
            keep_in_capability.append(task_id)
    return graduate, keep_in_capability


history = {
    "cap_parental_us": [False, True, True, True, True, True],  # 5 straight passes
    "cap_parental_uk": [True, True, False, True, True, True],  # flaky in last 5
    "cap_rbac_salary": [True, True, True],                     # too few trials
    "cap_sql_join": [False, False, False, False, False],       # still failing
}

graduated, remaining = partition_suite_updates(history, min_consecutive_passes=5)
assert graduated == ["cap_parental_us"]
assert remaining == ["cap_parental_uk", "cap_rbac_salary", "cap_sql_join"]
```

---

## Key takeaways

- **Reconcile strict EDD with error analysis.** Write deterministic outcome, schema, and RBAC checks before building. Author LLM-judge rubrics only after reading real transcripts.
- **Respect where TDD breaks.** Stochastic pass rates, run cost, uncalibrated judges, living datasets, and zero-commit drift make naive TDD fail on AI agents.
- **Run the 6-step sprint loop in order.** Write 20–50 balanced tasks, add code checks, and measure the baseline noise floor. Then make one change, read transcripts, and graduate stable tasks.
- **Separate capability suites from regression suites.** Graduate tasks only after `k` consecutive non-flaky passes, and refresh capability suites when they saturate near 98%.
- **Avoid the global absolute pass-rate trap.** Gate merges on paired base-branch comparisons over a frozen regression subset plus per-slice gates.

## Further reading

- [02 · CI/CD Gates, Coding Agents & Practice](./02-ci-gates-and-coding-agents.md) — 4-tier CI gates, coding-agent artifact separation, failure modes, and worked Acme walkthrough
- [Why Evals and Guardrails §5](../00-foundations/01-why-evals-and-guardrails.md#5-the-error-analysis-loop-analyze-measure-improve) — open and axial coding for error analysis
- [Running Offline Experiments](../02-offline-evals/08-running-offline-experiments.md) — McNemar's test, paired bootstrap CIs, and `pass^k`
- [Eval Selection §9.5](../05-decision-framework/01-eval-selection-decision-tree.md#95-which-checks-deserve-ongoing-effort) — check register, SPADE assertion pruning, and retirement cadence
- Anthropic (2026), [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) — balanced tasks, saturation, and transcript review
- Hamel Husain & Shreya Shankar, [AI Evals FAQ: Should I practice eval-driven development?](https://hamel.dev/blog/posts/evals-faq/#q-should-i-practice-eval-driven-development) — criteria drift and error-analysis-first critique
- Shankar et al. (2024), [Who Validates the Validators?](https://arxiv.org/abs/2404.12272) — empirical study of criteria drift
- Xia et al. (2024/2025), [Evaluation-Driven Development and Operations of LLM Agents (EDDOps)](https://arxiv.org/abs/2411.13768) — unifying offline and online evaluation loops
- Malte Ubl, Alice Alexandra Moore & Ido Pesok (Vercel, 2024), [Eval-driven development: Build better AI faster](https://vercel.com/blog/eval-driven-development-build-better-ai-faster) — practitioner overview of EDD and grader tiers
