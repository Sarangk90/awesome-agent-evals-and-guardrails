# 06 · Eval-Driven Development

> **TL;DR**
>
> - **Turn eval components into a daily habit.** Practice Eval-Driven Development (EDD) on every prompt, tool, retrieval, or model change.
> - **Separate upfront contracts from discovered rubrics.** Write deterministic outcome and policy checks before building. Add LLM judges after reading real traces.
> - **Gate on paired deltas, not moving averages.** Keep capability suites separate from frozen regression suites so harder tasks never break CI.
> - **Protect evals from coding agents.** Store datasets and rubrics as human-owned data artifacts, and keep a locked held-out split.

- **You will learn:**
    - How to run the 6-step EDD sprint loop on a single pull request
    - How to manage capability suites, graduation, and saturation without breaking CI gates
    - How to wire 4-tier CI/CD gates and diagnose CI-versus-production mismatches
    - How to keep coding agents from overfitting or reward-hacking your eval suite
- **Prerequisites:** [Why Evals and Guardrails](../00-foundations/01-why-evals-and-guardrails.md), [The Evals & Guardrails Map](../00-foundations/02-the-evals-and-guardrails-map.md), [Running Offline Experiments](../02-offline-evals/08-running-offline-experiments.md)
- **Related:** [Dataset Strategy](../01-datasets/01-dataset-strategy.md), [Agent Eval Environments & Graders](../02-offline-evals/09-agent-eval-environments-and-graders.md), [Implementation Playbook](../05-decision-framework/04-implementation-playbook.md)

The earlier sections explain **what to build** (datasets, metrics, monitors, guardrails) and **how to plan** a rollout. This section covers **how an engineer works on a Tuesday afternoon** when shipping a prompt, retriever, tool, or model change on **Acme Internal Assistant**.

---

## Start here if you are…

| You are… | Go to | Then |
|---|---|---|
| **Debating strict TDD vs. error-analysis-first evals** | [01 · Strict vs. loose EDD](./01-sprint-loop-and-suite-hygiene.md#1-what-edd-is-and-the-strict-vs-loose-debate) | [TDD vs. EDD](./01-sprint-loop-and-suite-hygiene.md#2-tdd-vs-edd-what-carries-over-and-where-tdd-breaks) |
| **Shipping a prompt, retriever, or tool PR today** | [01 · The 6-step sprint inner loop](./01-sprint-loop-and-suite-hygiene.md#3-the-6-step-sprint-inner-loop) | [02 · Tiered CI/CD gates](./02-ci-gates-and-coding-agents.md#1-tiered-cicd-gates) |
| **Watching CI turn red after adding harder eval tasks** | [01 · The absolute pass-rate gate trap](./01-sprint-loop-and-suite-hygiene.md#42-why-global-absolute-pass-rate-gates-break) | [Capability vs. regression hygiene](./01-sprint-loop-and-suite-hygiene.md#4-capability-evals-vs-regression-evals-and-suite-hygiene) |
| **Seeing green CI while live users report broken answers** | [02 · The 2×2 CI vs. production matrix](./02-ci-gates-and-coding-agents.md#2-the-ci-vs-production-diagnostic-matrix) | [Monitoring, Alerting & Drift](../03-online-evals-and-observability/04-monitoring-alerting-and-drift.md) |
| **Letting a coding agent tune prompts or edit agent code** | [02 · Practicing EDD with coding agents](./02-ci-gates-and-coding-agents.md#3-practicing-edd-with-coding-agents) | [Agent Eval Environments & Graders](../02-offline-evals/09-agent-eval-environments-and-graders.md) |
| **Wondering if a small bug needs a formal eval** | [02 · When not to write an eval](./02-ci-gates-and-coding-agents.md#42-when-not-to-write-an-eval) | [Eval Selection §9.5](../05-decision-framework/01-eval-selection-decision-tree.md#95-which-checks-deserve-ongoing-effort) |

---

## Guides in this section

| Guide | What it covers | Read when… |
|---|---|---|
| [01 · Sprint Loop & Suite Hygiene](./01-sprint-loop-and-suite-hygiene.md) | Strict vs. loose EDD, criteria drift, TDD vs. EDD, zero-commit drift, the 6-step sprint inner loop, capability vs. regression graduation, saturation, and the absolute pass-rate gate trap | You want the day-to-day workflow for building and curating evals in a sprint |
| [02 · CI/CD Gates, Coding Agents & Practice](./02-ci-gates-and-coding-agents.md) | Four-tier CI/CD gate matrix, noise-floor math, CI-vs-production diagnostics, Tests as Data for coding agents, EDD failure modes, when not to write an eval, worked Acme walkthrough, roles, and archetype deltas | You are wiring PR/nightly gates, supervising coding agents, or operationalizing EDD across a team |

---

## How the two guides connect

```mermaid
flowchart LR
    S["01 · Sprint inner loop<br/>20-50 balanced tasks -> code checks -> baseline -> change -> transcripts"] --> G["01 · Graduation & hygiene<br/>capability -> frozen regression"]
    G --> CI["02 · 4-tier CI/CD gates<br/>PR -> merge queue -> nightly -> drift"]
    CI --> CA["02 · Coding-agent controls<br/>Tests as Data + locked held-out"]
    CI --> DIAG["02 · CI vs. Prod 2x2<br/>catch real-traffic drift"]
    DIAG -->|"new failure traces"| S
```

1. **Run the inner loop in Guide 01.** Turn tickets or failure traces into balanced tasks, code checks, and regression items.
2. **Enforce gates and artifact separation in Guide 02** so pull requests, model upgrades, and coding agents cannot ship silent regressions.
3. **Feed live mismatches back into Guide 01** whenever production monitoring flags errors that green CI missed.

---

## How this section relates to the rest of the repo

| Need | Section |
|---|---|
| Core concepts, error analysis, and One Check Three Places | [00 · Foundations](../00-foundations/README.md) |
| Row schemas, split definitions, and production trace sampling | [01 · Datasets](../01-datasets/README.md) |
| Judge calibration, McNemar/bootstrap statistics, and eval sandboxes | [02 · Offline Evals](../02-offline-evals/README.md) |
| Online sampling, tracing, and drift alerts | [03 · Online Evals & Observability](../03-online-evals-and-observability/README.md) |
| Inline runtime enforcement and RBAC filters | [04 · Guardrails](../04-guardrails/README.md) |
| Macro 30/60/90-day rollout, check register, and maturity scorecard | [05 · Decision Framework](../05-decision-framework/README.md) |
| Eval platforms and guardrail tools | [07 · Tooling Landscape](../07-tooling-landscape/README.md) |
| Verified papers, practitioner essays, and standards | [08 · References](../08-references/README.md) |

---

## Key takeaways

- **EDD bridges theory and sprint execution.** Existing sections define your metrics and guardrails. EDD defines how you run them before every merge.
- **Reconcile upfront specs with error analysis.** Write code-based contracts before building, and write LLM-judge rubrics only after reading real transcripts.
- **Treat evals as living, protected data.** Curate saturated tasks, separate capability from regression suites, and lock held-out splits away from coding agents.

## Further reading

- [01 · Sprint Loop & Suite Hygiene](./01-sprint-loop-and-suite-hygiene.md)
- [02 · CI/CD Gates, Coding Agents & Practice](./02-ci-gates-and-coding-agents.md)
- [Implementation Playbook](../05-decision-framework/04-implementation-playbook.md) — macro zero-to-production rollout plan
