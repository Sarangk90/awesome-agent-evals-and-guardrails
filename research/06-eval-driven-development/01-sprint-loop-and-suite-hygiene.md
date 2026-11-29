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
| **Deterministic outcome & contract** | **Before building** (strict EDD) | Read-only SQL, valid citation IDs, and valid JSON schema. |
| **Security & RBAC policy** | **Before building** (strict EDD) | Role `employee` never sees `hr_partner` chunks or salary tables. |
| **Balanced positive/negative tasks** | **Before building** (strict EDD) | 15 answerable parental-leave questions plus 15 restricted questions that must abstain. |
| **Semantic quality rubric (LLM judge)** | **After reading 20–50 real traces** | Judge neutral tone and clear multi-region policy explanations. |

This split keeps the rigor of upfront specifications without freezing premature, inaccurate LLM rubrics.

### 1.3 When vibes beat heavy evals (and when both fail)

Not every experienced builder thinks you should start with a heavy eval suite. In late 2025, an open debate broke out across AI engineering teams.

Anthropic's early Claude Code team moved fast on internal dogfooding (*"mostly vibes"*) before formalizing narrow evals ([Latent Space](https://www.latent.space/p/claude-code), [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)). Based on that success, swyx argued that rigid eval suites can actually slow 0-to-1 product discovery. Monitoring builders such as Ben Hylak (Raindrop, who openly notes his vendor incentive) added a second critique. Static offline suites only catch failures you already know about ([Thoughts on Evals](https://www.raindrop.ai/blog/thoughts-on-evals)).

Shreya Shankar's response draws the clearest practical boundary ([In Defense of AI Evals](https://www.sh-reya.com/blog/in-defense-ai-evals/)). Light, vibes-first iteration works in only two settings:

1. **Post-trained domains** where frontier models already have strong built-in judgment, such as general coding.
2. **Intense internal dogfooding** where the builders themselves use the product all day with sharp domain taste.

Enterprise agents like **Acme Internal Assistant** fit neither exception. Engineers are not HR specialists, and RBAC or SQL failures hurt real employees silently.

At the same time, mature evals never eliminate the need for human taste. In May 2025, OpenAI shipped a sycophantic model update after *both* offline evals and A/B tests looked green ([Expanding on sycophancy](https://openai.com/index/expanding-on-sycophancy/)). Expert human testers had warned the model *"felt off,"* and overriding that human signal was *"the wrong call."*

> **Operational takeaway:** Use dogfooding to explore 0-to-1 prototypes quickly. Once real users depend on your agent, combine automated evals with continuous human review. Chip Huyen notes that the strongest AI teams still review **30 to 1,000 real outputs daily** ([AI Engineering Pitfalls](https://huyenchip.com/2025/01/16/ai-engineering-pitfalls.html)).

---

## 2. TDD vs. EDD: what carries over and where TDD breaks

Engineers trained in Test-Driven Development (TDD) bring great instincts to AI systems: small iterations, fast feedback, and automated regression protection. However, four structural differences break naive TDD habits.

| Dimension | Traditional TDD | Eval-Driven Development (EDD) | Operational impact in a sprint |
|---|---|---|---|
| **Pass signal** | Deterministic binary pass or fail. | Stochastic pass rate (`pass@k`, `pass^k`) with a noise floor. | Run `k` trials and use paired tests. |
| **Speed and cost** | Milliseconds and near-zero marginal cost. | Seconds to minutes, with API and sandbox spend. | Split checks into fast local gates and tiered CI ([Guide 02](./02-ci-gates-and-coding-agents.md#1-tiered-cicd-gates)). |
| **Test oracle trust** | Exact code assertions, trusted by default. | Noisy LLM judges until calibrated on human labels. | Never gate merges on unvalidated judges ([02-07](../02-offline-evals/07-llm-as-a-judge.md)). |
| **Spec stability** | Static spec. Red-to-green stays green. | Living dataset. Queries and criteria evolve continuously. | Schedule weekly trace review and quarterly curation. |
| **Cause of breakage** | Almost always a code or dependency commit. | **Zero-commit drift** breaks behavior with zero commits. | Run scheduled unchanged-code evals to catch external shifts. |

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

| Positive side (MUST happen) | Negative side (MUST NOT happen) | Failure prevented |
|---|---|---|
| Answer eligible US parental-leave questions with citations. | Abstain on unpublished 2027 benefits or peer leave dates. | Hallucination and RBAC leaks. |
| Call `search_docs` when policy text is missing. | Skip `search_docs` for formatting or chit-chat. | Tool over-triggering and latency bloat. |
| Call `create_ticket` after user confirms an outage. | Skip `create_ticket` for read-only ticket lookups. | Unwanted side effects. |

For dataset row schemas and slice coverage design, see [Dataset Strategy](../01-datasets/01-dataset-strategy.md).

Two field-tested task-sourcing rules save hours of wasted effort:

- **Source organic failures with weaker models.** Eugene Yan notes that synthetic failures invented by a strong model are often out-of-distribution ([Product Evals](https://eugeneyan.com/writing/product-evals)). Run a smaller or cheaper model on real prompts to harvest natural failure cases cheaply.
- **Never let an LLM write and grade its own test.** Box's AI PMs saw self-graded suites form a closed loop that falsely scores 100% ([Box](https://www.braintrust.dev/customers/box)).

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
3. **Inspect any task that scores 0% across all trials** or flips randomly in A/A runs. Fix ambiguous wording or broken fixtures first ([Agent Eval Environments §8](../02-offline-evals/09-agent-eval-environments-and-graders.md#8-validate-every-task-before-you-trust-it)).

For example, suppose five A/A runs of 100 tasks score 91%, 93%, 92%, 94%, and 92%. Your empirical noise floor is roughly ±2 points. Ignore single-run changes inside that band.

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

When you must build an LLM judge, four production scars keep judges trustworthy:

- **Avoid the "God Evaluator."** Never ask one judge prompt to score five dimensions at once. Eugene Yan reports he has never seen a multi-dimension judge work well ([Product Evals](https://eugeneyan.com/writing/product-evals)).
- **Prefer 3–5 sharp judges over 20–30 noisy ones.** Airbnb raised PM-to-judge agreement from **78% to 88%** with tighter rubrics. Whenever human experts disagreed on a label, the team stopped and fixed the spec ([Airbnb EDD](https://airbnb.tech/ai-ml/eval-driven-development-lessons-from-evaluating-genai-at-scale/)).
- **Split diff-finding from judgment on hard tasks.** Ramp saw seven judges disagree sharply (25% to 60% pass rates) on identical code. Splitting *"list differences"* from *"do they matter?"* lifted agreement from **54% to 76%**, and to **94%** with deliberation ([Ramp](https://builders.ramp.com/post/building-llm-judges-to-judge-llms)).
- **Watch for the strict-pass cliff.** Box struggled when all-or-nothing grading failed an answer with four of five facts well explained ([Box](https://www.braintrust.dev/customers/box)). Stripe saw a **78.1%** average criterion score drop to **29.4%** under strict all-criteria pass ([Stripe Evals](https://stripe.dev/blog/stripe-integration-evals-methodology)). Score criteria separately so you see partial progress during iteration.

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

## 4. Capability, regression, and frontier suites

Mixing brand-new stretch tasks with release-blocking tests breaks every CI pipeline. Keep **capability**, **regression**, and **frontier (aspirational)** suites strictly separate (building on [Agent Eval Environments §12](../02-offline-evals/09-agent-eval-environments-and-graders.md#12-capability-suites-vs-regression-suites)).

| Dimension | Regression suite | Capability suite | Frontier / aspirational suite |
|---|---|---|---|
| **Core question** | *"Did we break anything that worked?"* | *"Can we ship this sprint's feature?"* | *"Does a new model unlock parked bets?"* |
| **Expected pass rate** | Near 100% (95–100%). | Low at first (30–70%), climbing. | Very low today (~10%) or model-diffing. |
| **CI gate behavior** | Blocking. Merge fails on regressions. | Non-blocking hill-climbing dashboard. | Run on new model drops, never PR-blocking. |
| **How it changes** | Versioned graduation or curation PRs. | New tasks every sprint. Retire saturated ones. | Holds ambitious bets until models catch up. |

Why add a third **frontier / aspirational** suite? Once mature agents reach ~100% on regression evals, a new frontier model looks identical on your PR suite.

Notion runs separate **frontier evals** to see where new models actually differ. That setup lets 70 engineers ship new frontier models in **under 24 hours** ([Notion](https://www.braintrust.dev/customers/notion)). Braintrust similarly keeps *"aspirational"* evals scoring ~10% on today's models. When a new model crosses the threshold, the team ships a previously parked feature within weeks ([Braintrust](https://www.braintrust.dev/blog/five-lessons-evals)).

### 4.1 Graduation, saturation, and suite curation

Treat eval suites as living software assets with three lifecycle transitions (pair with the check register in [Eval Selection §9.5](../05-decision-framework/01-eval-selection-decision-tree.md#95-which-checks-deserve-ongoing-effort)):

1. **Graduation (capability → regression):** Do not promote a task after one lucky pass. Graduate it after `k` consecutive zero-flake passes (`k = 3` for costly multi-turn tasks, `k = 5` for Risk Tier 3) plus transcript review.
2. **Eval saturation:** When a capability suite reaches **~98%+ pass rate**, it stops separating strong changes from weak ones. Anthropic saw one-shot coding evals saturate and hide major multi-step gains ([Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)). Graduate the solved tasks and author harder ones.
3. **Periodic curation and retirement:** Every quarter, audit your regression suite using the check register in [Eval Selection §9.5](../05-decision-framework/01-eval-selection-decision-tree.md#95-which-checks-deserve-ongoing-effort). Quarantine flaky items, retire obsolete product features, and compress redundant checks so CI stays fast and cheap.

### 4.2 Why global absolute pass-rate gates break

Many teams configure CI with a single global threshold such as *"block merge if overall pass rate < 90%."*

That rule collapses the moment engineers add hard tasks.

Look at the exact math on **Acme Internal Assistant**:

- Your existing regression suite has **100 tasks** and passes **92** of them (**92.0%**). Your 90% gate is green.
- On Tuesday, an engineer adds **15 hard new capability tasks** to the same suite. Without changing a line of agent code, **5** of the new tasks pass.
- Combined pass rate drops from **92 / 100 (92.0%)** to **97 / 115 (84.3%)**.
- CI blocks the pull request even though nothing in the agent regressed. Engineers now feel punished for adding tough tests.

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
- **Separate regression, capability, and frontier suites.** Graduate tasks only after `k` consecutive non-flaky passes. Refresh capability suites near 98%, and keep frontier suites for <24h model upgrades.
- **Keep humans as a permanent backstop.** Even green offline evals and A/B tests can miss major flaws. Pair automated evals with regular human trace review.
- **Avoid the global absolute pass-rate trap.** Gate merges on paired base-branch comparisons over a frozen regression subset plus per-slice gates.

## Further reading

- [02 · CI/CD Gates, Coding Agents & Practice](./02-ci-gates-and-coding-agents.md) — 4-tier CI gates, fast eval tactics, coding-agent artifact separation, failure modes, and worked Acme walkthrough
- [Why Evals and Guardrails §5](../00-foundations/01-why-evals-and-guardrails.md#5-the-error-analysis-loop-analyze-measure-improve) — open and axial coding for error analysis
- [Running Offline Experiments](../02-offline-evals/08-running-offline-experiments.md) — McNemar's test, paired bootstrap CIs, and `pass^k`
- [Eval Selection §9.5](../05-decision-framework/01-eval-selection-decision-tree.md#95-which-checks-deserve-ongoing-effort) — check register, SPADE assertion pruning, and retirement cadence
- Anthropic (2026), [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) — balanced tasks, saturation, and transcript review
- Hamel Husain & Shreya Shankar, [AI Evals FAQ: Should I practice eval-driven development?](https://hamel.dev/blog/posts/evals-faq/#q-should-i-practice-eval-driven-development) — criteria drift and error-analysis-first critique
- Shreya Shankar (2025), [In Defense of AI Evals, for Everyone](https://www.sh-reya.com/blog/in-defense-ai-evals/) — when vibes-first iteration works and when it fails
- Chip Huyen (2025), [Common pitfalls when building generative AI applications](https://huyenchip.com/2025/01/16/ai-engineering-pitfalls.html) — daily human review and wrong-objective traps
- Eugene Yan (2025), [Product Evals in Three Simple Steps](https://eugeneyan.com/writing/product-evals) — binary rubrics, organic failures, and avoiding the God Evaluator
- Airbnb Engineering (2026), [Eval-driven development: Lessons from evaluating GenAI at scale](https://airbnb.tech/ai-ml/eval-driven-development-lessons-from-evaluating-genai-at-scale/) — 3–5 calibrated judges and expert disagreement rules
- Ramp Engineering (2026), [Building LLM Judges to Judge LLMs](https://builders.ramp.com/post/building-llm-judges-to-judge-llms) — splitting diff identification from severity judgment
- OpenAI (2025), [Expanding on what we missed with sycophancy](https://openai.com/index/expanding-on-sycophancy/) — why human vibe checks still matter when evals and A/B tests are green
- Xia et al. (2024/2025), [Evaluation-Driven Development and Operations of LLM Agents (EDDOps)](https://arxiv.org/abs/2411.13768) — unifying offline and online evaluation loops
- Malte Ubl, Alice Alexandra Moore & Ido Pesok (Vercel, 2024), [Eval-driven development: Build better AI faster](https://vercel.com/blog/eval-driven-development-build-better-ai-faster) — practitioner overview of EDD and grader tiers
