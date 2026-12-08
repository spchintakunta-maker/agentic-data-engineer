# ADE documentation

[Project home](../README.md) · [Quick start](../README.md#start-the-workbench) · [Choose a runner](HARNESSES.md)

## Use ADE

| Goal | Guide |
|---|---|
| Install and open the local dashboard | [Getting started](GETTING_STARTED.md) |
| Learn what agents, tools, and artifacts do | [ADE concepts](CONCEPTS.md) |
| Create a project and review the first result | [Walkthrough](WALKTHROUGH.md) |
| Configure a model, use LiteLLM, or run work inside Claude Code or Codex | [Models and harnesses](HARNESSES.md) |
| Understand feedback, approvals, preferences, and lessons | [Review and memory](REVIEW_AND_MEMORY.md) |
| Design a sales model from four related tables | [Jaffle Shop exercise](JAFFLE_SHOP.md) |
| Run an ADE project from request to release | [Orders replay tutorial](../demos/orders-replay/TUTORIAL.md) |
| Reproduce a duplicate order after a retry | [Orders replay demo](../demos/orders-replay/README.md) |

## Understand the system

| Question | Guide |
|---|---|
| What runs locally, and where does my data live? | [Architecture and tech stack](DESIGN.md) |
| Who owns each phase, and where does a failed check go? | [Agent orchestration](ORCHESTRATION.md) |
| What can each agent do? | [Agent catalog](AGENT_CATALOG.md) and [tool reference](TOOLS.md) |
| What does a worker receive and return? | [Job, artifact, and completion contracts](CONTRACTS.md) |
| What has been tested? | [Evaluation](EVALUATION.md), [verification](VERIFICATION.md), and [requirement coverage](REQUIREMENTS.md) |

## Work on ADE

| Directory | What it contains |
|---|---|
| [ade](../ade/) and [web](../web/) | Python runtime and browser dashboard. |
| [agents](../agents/), [skills](../skills/), and [config](../config/) | Role instructions, reusable procedures, and catalogs used by the runtime. |
| [docs](README.md) and [demos](../demos/) | Guides and hands-on workshops. |
| [examples](../examples/) | Small fixtures used to illustrate individual tools. |
| [tests](../tests/) and [evals](../evals/) | Automated regression tests and separately scored model evaluation cases. |
| [scripts](../scripts/) and [.github](../.github/) | Catalog generation, packaging, verification and CI workflows. |

The [runtime](../ade/runtime.py) claims and completes jobs. The [orchestration rules](../ade/orchestration.py) route handoffs. The [tool broker](../ade/tools.py) checks permissions, and the [store](../ade/store.py) records results. The [web interface](../web/) and [CLI](../ade/cli.py) call the [same service](../ade/service.py).

To change an agent, start with the [agent template](AGENT_TEMPLATE.md) and [catalog generator](../scripts/build_catalog.py). For a change to the repository itself, see [contributing](../CONTRIBUTING.md), [security](../SECURITY.md), and [publishing](PUBLISHING.md).
