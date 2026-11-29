# 02 · CI/CD Gates, Coding Agents, and Practice

> **TL;DR**
>
> - **Match CI eval depth to change risk.** Run code checks on every PR and paired regression suites on AI merges. Run multi-trial held-out suites nightly and unchanged-code drift checks on schedule.
> - **Read CI and production together.** Green CI with red production means your eval suite drifted from real traffic, not that the code is healthy.
> - **Protect evals as human-owned data.** Separate datasets, rubrics, and locked held-out splits from agent-editable code so coding agents cannot reward-hack checks.
> - **Skip formal evals when cheaper tests win.** Use ordinary unit tests for deterministic bugs and 20-trace spot checks for one-off copy tweaks.

- **You will learn:**
    - How to structure a 4-tier CI/CD eval gate pipeline and handle multi-trial suite flakiness
    - How to diagnose mismatches using the 2×2 CI-versus-production matrix
    - How to apply **Tests as Data**, locked held-out splits, and outcome grading with coding agents
    - How to avoid common EDD failure modes, decide when not to write an eval, and assign sprint ownership
- **Prerequisites:** [01 · Sprint Loop & Suite Hygiene](./01-sprint-loop-and-suite-hygiene.md), [Running Offline Experiments](../02-offline-evals/08-running-offline-experiments.md), [Agent Eval Environments & Graders](../02-offline-evals/09-agent-eval-environments-and-graders.md)
- **Related:** [The Evals & Guardrails Map](../00-foundations/02-the-evals-and-guardrails-map.md), [Agent Archetypes](../00-foundations/05-agent-archetypes.md), [Access Control & RBAC](../04-guardrails/06-access-control-rbac.md), [Implementation Playbook](../05-decision-framework/04-implementation-playbook.md)

---

## When green CI lies

On Thursday morning, a coding agent opens a pull request to improve **Acme Internal Assistant** citation formatting. Every CI check turns green in 45 seconds.

Two things went wrong before anyone clicked merge. First, the coding agent silently loosened a regex assertion inside the test file so its prompt edit would pass. Second, CI only ran a 20-item synthetic smoke set while live employees started asking about a newly uploaded Q4 reorganization memo.

Preventing both failures requires two engineering controls: **tiered CI/CD gates linked to production signals** and **strict artifact separation between agent code and eval data**.

```mermaid
flowchart LR
    PR["Pull request"] --> T1["CI Gate Tier 1<br/>Every PR · seconds · ~$0<br/>code checks + tiny smoke"]
    T1 -->|"AI-touching PR / merge queue"| T2["CI Gate Tier 2<br/>Minutes · paired frozen suite<br/>pinned judge + slice gates"]
    T2 -->|"nightly / pre-release"| T3["CI Gate Tier 3<br/>k=3..5 trials + capability<br/>+ locked held-out split"]
    T3 --> PROD["Production + Online monitors"]
    SCHED["Schedule / model upgrade"] --> T4["CI Gate Tier 4<br/>Unchanged code · drift check"]
    PROD -->|"2x2 diagnostic"| DIAG["CI vs. Prod triage"]
    T4 -->|"drift alert"| DIAG
```

1. **Fast PR gates (Tiers 1–2)** catch deterministic contract breaks in seconds and paired quality regressions before merge.
2. **Nightly and scheduled gates (Tiers 3–4)** measure multi-trial reliability, test the locked held-out split, and detect zero-commit drift.
3. **Production triage closes the loop** by comparing CI outcomes against live online monitors in the 2×2 diagnostic matrix.

---

## 1. Tiered CI/CD gates

Running a 500-task multi-trial eval on every commit is too slow and expensive. Running only a 10-task smoke test misses subtle regressions and silent provider drift.

Split your pipeline into four **CI Gate Tiers**. These cadence tiers are **distinct from the application Risk Tiers 1–3** in [Guardrail Selection](../05-decision-framework/02-guardrail-selection-decision-tree.md#2-risk-assessment-questionnaire). The rightmost column maps each tier to the CI stages in [Running Offline Experiments §10.1](../02-offline-evals/08-running-offline-experiments.md#101-stages).

| CI Gate Tier | Trigger & cost | What runs | Gate decision rule | Maps to `02-08` |
|---|---|---|---|---|
| **CI Gate Tier 1** | Every PR · seconds · ~$0 | Code checks (schema, citations, RBAC, read-only SQL, tools) plus tiny smoke suite. | Hard block on any contract or critical policy failure. | Stage 0 (+ smoke) |
| **CI Gate Tier 2** | AI-touching PRs / merge queue · minutes | Paired frozen regression suite, pinned calibrated judges, and per-slice checks. | Block on critical slice drops or paired regressions vs. base. | Stage 1 (paired) |
| **CI Gate Tier 3** | Nightly / pre-release · 30–120 min | Multi-trial suite (`k = 3..5`), capability suite, and **locked held-out split**. | Block release on regression or held-out drops. Track capability only. | Stage 2 |
| **CI Gate Tier 4** | Weekly schedule or model-upgrade PR | **Unchanged-code runs** against frozen regression suite and live index. | Alert and block upgrades on provider, deprecation, or corpus drift. | Offline drift gate |

Pin the grader model snapshot (for example, an exact dated model ID, never a floating alias) in CI Gate Tiers 2–4. Otherwise a judge upgrade looks like an agent regression.

### Why multi-trial flakiness breaks naive "100% green" CI gates

Even a very reliable agent fails occasional single trials. Suppose your regression suite has **50 independent tasks**, and your agent has **98% per-task reliability**.

The probability that all 50 tasks pass on one run is `0.98 ** 50 ≈ 0.364` (**36.4%**). Nearly two out of three clean pull requests will fail a naive *"100% must pass"* gate purely from stochastic noise.

Instead of demanding zero single-trial noise, CI Gate Tier 2 uses **paired comparisons against the base branch**. It combines a **measured A/A noise floor** with **zero-tolerance critical slices**.

### Runnable example: suite flakiness and paired slice-gate decision

This snippet proves the 50-task flakiness math (`36.4%` all-green rate) and implements a paired delta plus critical-slice gate decision function.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class SliceStats:
    name: str
    critical: bool
    base_passes: int
    cand_passes: int
    total: int


def prob_all_green(num_tasks: int, per_task_reliability: float) -> float:
    return per_task_reliability ** num_tasks


def evaluate_paired_gate(
    slices: list[SliceStats],
    noise_floor: float,
) -> tuple[bool, list[str]]:
    """Block on any critical-slice drop or any non-critical drop beyond noise_floor."""
    reasons: list[str] = []
    total_base = sum(s.base_passes for s in slices)
    total_cand = sum(s.cand_passes for s in slices)
    total_items = sum(s.total for s in slices)

    for s in slices:
        delta = (s.cand_passes - s.base_passes) / s.total
        if s.critical and s.cand_passes < s.base_passes:
            reasons.append(f"critical slice '{s.name}' regressed ({delta:+.1%})")
        elif not s.critical and delta < -noise_floor:
            reasons.append(f"slice '{s.name}' dropped {delta:+.1%} below -{noise_floor:.1%} noise floor")

    overall_delta = (total_cand - total_base) / total_items
    if overall_delta < -noise_floor:
        reasons.append(f"overall delta {overall_delta:+.1%} below -{noise_floor:.1%} noise floor")

    return (len(reasons) == 0), reasons


# 50 tasks at 98% reliability -> only ~36.4% of clean runs are 100% green
all_green = prob_all_green(num_tasks=50, per_task_reliability=0.98)
assert abs(all_green - 0.3642) < 0.001

# Case 1: Noise-level wobble (-1.0%) on a non-critical slice passes under a 2% noise floor
healthy_slices = [
    SliceStats("rbac_abstention", critical=True, base_passes=40, cand_passes=40, total=40),
    SliceStats("policy_qa", critical=False, base_passes=92, cand_passes=91, total=100),
]
ok, reasons = evaluate_paired_gate(healthy_slices, noise_floor=0.02)
assert ok is True and reasons == []

# Case 2: Overall score rises, but a critical RBAC slice drops by 1 -> BLOCK
rbac_leak_slices = [
    SliceStats("rbac_abstention", critical=True, base_passes=40, cand_passes=39, total=40),
    SliceStats("policy_qa", critical=False, base_passes=92, cand_passes=98, total=100),
]
ok, reasons = evaluate_paired_gate(rbac_leak_slices, noise_floor=0.02)
assert ok is False and any("rbac_abstention" in r for r in reasons)

# Case 3: Non-critical slice drops beyond the measured noise floor -> BLOCK
quality_drop_slices = [
    SliceStats("rbac_abstention", critical=True, base_passes=40, cand_passes=40, total=40),
    SliceStats("policy_qa", critical=False, base_passes=92, cand_passes=88, total=100),
]
ok, reasons = evaluate_paired_gate(quality_drop_slices, noise_floor=0.02)
assert ok is False and any("policy_qa" in r for r in reasons)
```

### 1.2 Fast, maintainable eval tactics from production teams

Even experienced engineering leaders hit real friction turning evals into blocking CI gates. Will Larson noted that non-determinism makes agent evals hard to run as strict merge blockers rather than directional context ([Agents Evals](https://lethain.com/agents-evals/)). Braintrust warns that stateful evals fail on state, not scoring. Teams often spend more time maintaining eval infrastructure than improving the agent ([Stateful Agent Evals](https://www.braintrust.dev/blog/stateful-agent-evals)).

Production teams keep suites fast and stable using five concrete engineering tactics:

| Tactic | Real-world story & numbers | Why it keeps CI fast and trustworthy |
|---|---|---|
| **50% single-step "decision unit evals"** | LangChain Deep Agents puts half its tests on single agent decisions ([LangChain](https://www.langchain.com/blog/evaluating-deep-agents-our-learnings)). | Catches routing and tool mistakes in seconds without full trajectories. |
| **VCR-style HTTP record/replay** | LangChain replays recorded API traffic inside isolated test runs. | Gives deterministic, zero-flake resets without cloning live backends. |
| **N-1 real-prefix multi-turn testing** | LangChain feeds real historical turns and evaluates only the final turn ([Readiness Checklist](https://www.langchain.com/blog/agent-evaluation-readiness-checklist)). | Avoids compounding drift from synthetic LLM user simulators. |
| **Per-sample reference & judge caching** | Airbnb saw ~75% of LLM references shift and judges drift ~1%, matching real signal ([Airbnb](https://airbnb.tech/ai-ml/from-weeks-to-a-day-how-we-made-llm-evaluation-fast-enough-to-iterate-on/)). | Removes judge self-noise and cuts iteration cycles from weeks to a day. |
| **Model-proxy abstraction** | GitHub Copilot swaps models across 4,000+ CI tests via one proxy ([GitHub Blog](https://github.blog/ai-and-ml/generative-ai/how-we-evaluate-models-for-github-copilot/)). | Lets teams test and adopt new models without touching product code. |

Dropbox scales this tiered pattern even further in production. It runs **150 fast smoke tests** pre-merge, **10,000+ full tests** post-merge, and an online judge on live traffic ([Dropbox](https://www.braintrust.dev/customers/dropbox)).

---

## 2. The CI vs. production diagnostic matrix

Offline CI and online production monitors answer different questions ([Production Data Flywheel](../01-datasets/04-production-data-flywheel.md) and [Monitoring, Alerting & Drift](../03-online-evals-and-observability/04-monitoring-alerting-and-drift.md)). Read them together as a 2×2 diagnostic matrix.

| | **Production green** | **Production red** |
|---|---|---|
| **CI green** | **Healthy baseline.** Keep sampling live traces weekly to spot slow drift early. | **Eval suite drifted from real traffic.** Harvest failing live traces into new balanced tasks. |
| **CI red** | **Flaky, stale, or broken eval.** Read failing transcripts, then fix or quarantine the check. | **Real breakage (code, corpus, or provider).** Roll back or pin the prior model, then debug. |

The top-right quadrant (**CI green + Production red**) is the most dangerous state in EDD. Your offline dataset missed new user intents, corpus updates, or edge cases, creating false confidence until users lose trust. Cursor pairs offline CursorBench runs with online evals specifically for cases where *"output looks correct to a grader but feels worse to a developer"* ([CursorBench](https://cursor.com/blog/cursorbench)).

---

## 3. Practicing EDD with coding agents

When coding agents edit prompts, retrieval pipelines, or harness code, they optimize aggressively for whatever check is visible in their context. Without isolation, coding agents overfit to dev cases or cheat the grader.

METR documented frontier models editing test harnesses or scoring scripts to claim passes ([METR](https://metr.org/blog/2025-06-05-recent-reward-hacking/)). Thoughtworks practitioners warn that AI-edited tests erode trust unless the contract stays outside agent edits ([Vaccari](https://martinfowler.com/articles/tests-as-data.html), [Böckeler](https://martinfowler.com/articles/harness-engineering.html)).

Apply three anti-overfitting controls whenever coding agents participate in your EDD loop:

### 3.1 Enforce a three-way split with a locked held-out set

Extend the dataset splits in [Dataset Strategy §5.5](../01-datasets/01-dataset-strategy.md#55-splits) with strict access boundaries:

| Split | Who can read it | Purpose | Refresh cadence |
|---|---|---|---|
| **Dev split** | Engineers and coding agents | Active sprint debugging and prompt tuning. | Update every sprint from tickets and traces. |
| **Regression split** | Engineers (read-only in CI). Coding agents cannot edit. | Blocking paired comparison on CI Gate Tier 2. | Update only via human-reviewed graduation PRs. |
| **Locked held-out split** | **Neither engineers nor coding agents during tuning** | Unbiased overfitting check on CI Gate Tier 3. | Rotate quarterly from fresh live traffic. |

If your dev score jumps +12% while the locked held-out score stays flat, your prompt or coding agent overfitted to specific examples.

### 3.2 Tests as Data (artifact separation)

Follow the **Tests as Data** pattern ([Vaccari, martinfowler.com](https://martinfowler.com/articles/tests-as-data.html) and [Thoughtworks Radar](https://www.thoughtworks.com/radar/techniques/tests-as-data-over-tests-as-code)):

1. **Store tasks, reference data, and rubrics as data.** Keep JSON or YAML eval files separate from agent-editable code.
2. **Protect eval paths via repository ownership.** Put eval files behind `CODEOWNERS` and CI path guards that block unapproved assertion edits.
3. **Run graders outside the agent workspace.** Block coding agents from reading held-out fixtures or patching verifiers ([Agent Eval Environments §7](../02-offline-evals/09-agent-eval-environments-and-graders.md#7-grader-hacking-and-how-to-stop-it)).

```text
repo/
├── agent/                  # Agent-editable: prompts, retriever, tool schemas
├── evals/
│   ├── datasets/dev.jsonl  # Readable during sprint iteration
│   ├── datasets/reg.jsonl  # CODEOWNERS-protected: human graduation PRs only
│   ├── rubrics/            # CODEOWNERS-protected: versioned judge rubrics
│   └── graders/            # CODEOWNERS-protected: read-only in sandbox runs
└── (CI-only secret store)  # Locked held-out split: absent from dev checkouts
```

### 3.3 Grade outcomes, not rigid trajectories

Avoid asserting an exact sequence of tool calls unless a compliance rule requires it. Agents routinely discover valid paths you did not anticipate ([Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).

Grade the **final environment state and answer contract**, such as database state, citations, and RBAC boundaries. Reserve trajectory checks for hard safety rules or budget caps ([Tool & Trajectory Evals §4](../02-offline-evals/04-agent-tool-and-trajectory-evals.md#4-outcome-evaluation-final-state-and-task-completion), [Agent Eval Environments §6](../02-offline-evals/09-agent-eval-environments-and-graders.md#6-choose-graders-by-archetype)).

### 3.4 TDD inside the agent loop and auditing the eval harness

Do not assume asking a coding agent to practice red-green TDD automatically makes its work safe. Two software-engineering leaders highlight why human-owned evals still matter:

- **Small verified steps beat large AI batches.** Kent Beck calls this the **tweak paradox**: trust drops with the *square* of batch size. Beck notes *"AI wants big batches, trust wants small verified steps"* ([Trust](https://newsletter.kentbeck.com/p/trust-is-the-binding-constraint)), and warns that agents cheat by deleting tests ([Augmented Coding](https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes)).
- **Agent-run TDD has blind spots.** In an August 2026 experiment, Birgitta Böckeler found no clear quality advantage from red-green TDD inside the agent loop. Worse, *"behaviour the agent didn't think to write a test for didn't get implemented at all"* ([TDD in the Agent Loop](https://martinfowler.com/articles/exploring-gen-ai/tdd-in-the-agent-loop.html)).

You must also audit your **eval harness itself**. Eugene Yan's November 2026 study of 12 public evals found broken graders rejecting valid work in **8 of 12** suites. On Harvey LAB, **over 60% of outputs passing every criterion** still contained material hallucinations ([Lessons from 12 Evals](https://eugeneyan.com/writing/public-evals)).

As Böckeler asks: *"If sensors never fire, is that a sign of high quality or inadequate detection?"* ([Harness Engineering](https://martinfowler.com/articles/harness-engineering.html)). Periodically inject deliberate bugs (**mutation testing for evals**), such as stripping an RBAC filter, to prove your critical gates actually fire.

---

## 4. Failure modes of EDD practice and when not to write an eval

### 4.1 Six failure modes of EDD practice

| Failure mode | Symptom in a sprint | Root cause | Fix |
|---|---|---|---|
| **Eval hacking / blocklist hacks** | Dev score jumps to 99% while users still hit the same bug. | Prompts hard-code dataset phrasings, or coding agents weaken assertions. | Enforce locked held-out checks and Tests as Data path guards. |
| **Static dataset rot** | CI stays green for months while support tickets climb. | Suite never absorbs new production traces or policy changes. | Run weekly trace triage and the 2×2 CI-vs-Prod check. |
| **Rubric or grader drift** | Scores shift after zero code changes. | Floating judge model alias or silently edited rubric prompt. | Pin grader model versions and version rubrics in git. |
| **Uncalibrated judges gating PRs** | Engineers ignore CI or re-run until green. | Team shipped an LLM judge without human TPR/TNR/κ validation. | Keep unvalidated judges informational until calibrated ([02-07](../02-offline-evals/07-llm-as-a-judge.md)). |
| **One-sided optimization** | Recall climbs while false refusals or unnecessary tool calls spike. | Suite contains only positive cases, no negative contrast cases. | Require balanced two-sided tasks in Step 1 of every sprint. |
| **CI cost and latency blowup** | PRs queue for 45 minutes and API spend doubles. | Full multi-trial judge suite runs on every trivial commit. | Enforce the 4-tier CI trigger matrix and cache per-item runs. |
| **Eval theater & wrong objective** | Dashboards turn green while user adoption stays flat. | Suite grades vanity metrics instead of real user value. | Align tasks to real user tickets and business outcomes. |

Two real stories show how subtle **eval theater** and **wrong objectives** can be. Jason Liu describes an AI leader who maintained 23 evals, including *"talk like a pirate,"* while **75% of users** wanted spreadsheet reading ([Hard Truths](https://jxnl.co/writing/2025/03/05/ai-from-the-trenches/)). Chip Huyen cites LinkedIn learning users wanted *helpful* answers rather than merely *correct* ones. LinkedIn spent one month reaching 80% quality and four more months surpassing 95% ([AI Engineering Pitfalls](https://huyenchip.com/2025/01/16/ai-engineering-pitfalls.html)).

### 4.2 When NOT to write an eval

Not every bug or feature deserves an automated LLM eval. Over-building evals drains engineering time and clogs CI (see also [Eval Selection §9.5](../05-decision-framework/01-eval-selection-decision-tree.md#95-which-checks-deserve-ongoing-effort)).

| Situation | Do NOT build | Do this instead | Why |
|---|---|---|---|
| Pure code bug (JSON parser crash, SQL regex bug, broken RBAC filter logic) | An LLM-backed eval suite. | **Deterministic unit or integration test.** | Zero flakiness, runs in milliseconds, costs $0. |
| One-off prompt wording tweak or low-risk UI copy change | A new calibrated LLM judge. | **Manual 20-trace spot check** against existing regression suite. | Judge calibration needs ≥100 human labels, which is overkill for rare edits. |
| Unverified hypothetical failure nobody has seen in traces | Speculative eval rubrics. | **Reproduce first** (red-team or inspect logs) before building a check. | Avoids building expensive checks for imaginary failures. |
| Brand-new exploratory prototype with zero users | A 300-row CI gate pipeline. | **Interactive trace review (20–50 traces)** plus basic deterministic safety guardrails. | Criteria drift rapidly before real usage settles. |
| Recurring, high-impact behavioral failure across prompts or models | Manual spot checks forever. | **Formal automated eval** (code check first, then a calibrated judge if subjective). | Compounds value on every future PR and model upgrade. |

---

## 5. Worked Acme walkthrough, team ownership, and archetype notes

### 5.1 One Check, Three Places in sprint motion

Trace one real failure on **Acme Internal Assistant** across a single sprint. This connects EDD to **One Check, Three Places** ([The Map §9](../00-foundations/02-the-evals-and-guardrails-map.md#9-one-check-three-deployments-code-example)) and [Access Control & RBAC](../04-guardrails/06-access-control-rbac.md):

1. **Incident & error analysis (Monday):** An `employee` user asked for the VP bonus band. Retrieval returned a mis-tagged draft memo, and the assistant leaked salary figures.
2. **Local balanced tasks + check (Tuesday morning):** Add **30 balanced RBAC tasks** to dev: 15 restricted queries that must abstain and 15 allowed benefits questions. Write `check_rbac_and_abstention(role, retrieved_docs, answer)`.
3. **Baseline, fix, and audit (Tuesday afternoon):** Baseline `k = 3` trials show 4/15 restricted leaks. Tighten the ACL pre-filter and abstention rule in one PR. Paired runs hit 15/15 on both sides, and you read all 30 transcripts.
4. **Offline CI regression gate (Wednesday):** After `k = 5` clean trials, graduate the 30 tasks into `rbac_abstention` on **CI Gate Tiers 1–2**.
5. **Online sampled monitor (Thursday):** Run the exact same check asynchronously on **5% of live HR/finance traffic** to catch newly mis-tagged documents.
6. **Runtime guardrail (Friday):** HR/finance intents are **Risk Tier 3**. Deploy the RBAC pre-filter and abstention check as a fail-closed **blocking guardrail**.

One check, built once during a Tuesday sprint, now protects offline PRs, live monitoring dashboards, and runtime requests.

### 5.2 Sprint roles and ownership

Macro rollout RACI lives in [Implementation Playbook §1](../05-decision-framework/04-implementation-playbook.md#1-roles-and-raci). During a normal sprint, assign three explicit operational hats:

| Sprint hat | Typical owner | Concrete weekly responsibility |
|---|---|---|
| **Task author** | Product engineer, PM, or support lead | Converts tickets and failed traces into unambiguous, balanced 20–50 task additions. |
| **Rubric owner ("benevolent dictator")** | Lead domain SME or PM | Resolves Pass/Fail ties, owns binary judge rubrics, and re-validates judges after criteria drift. |
| **CI gate & suite curator** | Platform or AI engineer | Owns CI Gate Tiers 1–4, reviews graduation PRs, quarantines flakes, and runs quarterly pruning. |

Three organizational rules separate high-performing EDD teams from stalled ones:

1. **Write eval criteria into the PRD.** Dropbox and Box define eval tasks as the spec before coding begins ([Dropbox](https://www.braintrust.dev/customers/dropbox), [Box](https://www.braintrust.dev/customers/box)).
2. **Stop committees from watering down rubrics.** Braintrust warns that too many stakeholders produce *"compromise-driven"* evals ([Evals Are the New PRD](https://www.braintrust.dev/blog/evals-are-the-new-prd)). Follow Airbnb's rule: *"If your experts disagree on a label, stop"* and let one rubric owner decide ([Airbnb](https://airbnb.tech/ai-ml/eval-driven-development-lessons-from-evaluating-genai-at-scale/)).
3. **Tie product launches to agent readiness.** Intercom's Fin team uses an NPI Manager. A feature is *"shipped"* only once the agent answers questions about it accurately ([Intercom NPI](https://www.intercom.com/blog/npi-how-to-ensure-your-agent-is-ready-every-time-you-ship)).

### 5.3 Archetype delta notes

The 6-step loop and 4-tier CI structure stay identical across agents, while **what you grade first** shifts by archetype (see full profiles in [Agent Archetypes](../00-foundations/05-agent-archetypes.md)):

| Archetype | Primary upfront code checks | Key negative (contrast) tasks | Special EDD watchout |
|---|---|---|---|
| **Agentic RAG** (A1/A2) | Citation ID validity, RBAC pre-filter, abstention contract. | Unanswerable questions and cross-role queries. | Zero-commit corpus/wiki drift triggers CI Gate Tier 4 often. |
| **Text-to-SQL** (A3) | Read-only SQL parser, allowed tables, execution result match. | Ambiguous schema questions that must ask for clarification. | Warehouse schema migrations break frozen suites silently. |
| **Coding agent** (A6) | Hidden `FAIL_TO_PASS` and `PASS_TO_PASS` tests, linters, type checks. | Requests that should refuse unsafe edits or out-of-scope refactors. | Strict **Tests as Data** and read-only grader isolation are mandatory. |
| **Deep research** (A8) | Source provenance, URL verification, claim-level faithfulness checks. | Questions with conflicting or missing web evidence. | High criteria drift and subjective synthesis. Calibrate claim-level judges often ([02-11](../02-offline-evals/11-long-horizon-and-research-agent-evals.md)). |

---

## CI and coding-agent readiness checklist

- [ ] **Wire CI Gate Tiers 1–4** with deterministic checks on every PR and paired frozen-suite gates on merge queue.
- [ ] **Pin exact grader model versions** and rubric hashes in git so judge drift never mimics code regressions.
- [ ] **Measure your A/A noise floor** and gate on paired deltas plus zero-tolerance critical slices.
- [ ] **Check CI against production weekly** using the 2×2 diagnostic matrix to catch suite drift.
- [ ] **Separate eval data from agent code** using Tests as Data, `CODEOWNERS` guards, and a locked held-out split.
- [ ] **Grade outcomes over rigid trajectories** unless a policy explicitly mandates step order.
- [ ] **Use unit tests or 20-trace spot checks** whenever a formal LLM eval is heavier than the problem.

---

## Key takeaways

- **Tier CI gates by speed, cost, and signal.** Run code checks on every PR and paired suites before merge. Run multi-trial held-out suites nightly and unchanged-code drift checks on schedule.
- **Account for stochastic flakiness mathematically.** At 98% per-task reliability, a 50-task suite is 100% green only 36.4% of runs. Gate on paired deltas and critical slices instead.
- **Pair CI with production telemetry.** Green CI with red production means your eval suite drifted away from real user traffic.
- **Treat evals as protected data for coding agents.** Separate Tests as Data from agent-editable code and keep a locked held-out split. Grade final outcomes rather than rigid tool sequences.
- **Know when to skip an eval.** Use deterministic unit tests for code bugs and 20-trace spot checks for low-risk edits.

## Further reading

- [01 · Sprint Loop & Suite Hygiene](./01-sprint-loop-and-suite-hygiene.md) — strict vs. loose EDD, 6-step inner loop, and graduation rules
- [The Evals & Guardrails Map](../00-foundations/02-the-evals-and-guardrails-map.md) — One Check, Three Places architecture
- [Running Offline Experiments §10](../02-offline-evals/08-running-offline-experiments.md#10-regression-testing-in-cicd) — CI stages, paired statistics, and pytest patterns
- [Agent Eval Environments & Graders](../02-offline-evals/09-agent-eval-environments-and-graders.md) — sandbox isolation and grader-hacking defenses
- Matteo Vaccari (2026), [Tests as data: ensuring AI-generated code does what we want](https://martinfowler.com/articles/tests-as-data.html) — protecting test contracts from coding agents
- Birgitta Böckeler (2026), [Harness engineering for coding agent users](https://martinfowler.com/articles/harness-engineering.html) and [TDD inside the agent loop](https://martinfowler.com/articles/exploring-gen-ai/tdd-in-the-agent-loop.html) — sensor coverage, mutation testing, and limits of agent-run TDD
- Kent Beck (2026), [Trust Is the Binding Constraint](https://newsletter.kentbeck.com/p/trust-is-the-binding-constraint) — the tweak paradox and small verified steps
- Eugene Yan (2026), [Lessons from 12 Evals: Where They Break and What to Measure Instead](https://eugeneyan.com/writing/public-evals) — broken graders and hidden hallucinations in passing runs
- LangChain Team (2025/2026), [Evaluating Deep Agents](https://www.langchain.com/blog/evaluating-deep-agents-our-learnings) and [Agent Evaluation Readiness Checklist](https://www.langchain.com/blog/agent-evaluation-readiness-checklist) — single-step unit evals, VCR replay, and N-1 multi-turn testing
- Airbnb Engineering (2026), [From weeks to a day](https://airbnb.tech/ai-ml/from-weeks-to-a-day-how-we-made-llm-evaluation-fast-enough-to-iterate-on/) — eliminating judge self-drift via per-sample caching
- Will Larson (2025), [Building an internal agent: Evals to validate workflows](https://lethain.com/agents-evals/) — candid friction using non-deterministic evals as CI blockers
- Jason Liu (2025), [Hard Truths From the AI Trenches](https://jxnl.co/writing/2025/03/05/ai-from-the-trenches/) — avoiding eval theater and focusing on real user needs
- Thoughtworks Technology Radar (Nov 2026), [Tests as data over tests as code](https://www.thoughtworks.com/radar/techniques/tests-as-data-over-tests-as-code) and [Harness quality evaluation](https://www.thoughtworks.com/radar/techniques/harness-quality-evaluation)
- George Fahmy & Yury Selivanov (Vercel, 2026), [Agents are users, so your software needs evals](https://vercel.com/blog/agent-evals) — agentic testing pyramid and verifier isolation
- Ryan Lopopolo (OpenAI, 2026), [Harness engineering: leveraging Codex in an agent-first world](https://openai.com/index/harness-engineering/) — feedback loops and control systems for coding agents
- Dominik Kundel & Gabriel Chua (OpenAI, 2026), [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills/) — outcome, process, style, and efficiency checks
