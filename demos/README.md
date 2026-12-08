# ADE demo catalog

| Experience | What you will learn | Requirements | Account |
|---|---|---|---|
| [Orders replay workshop](orders-replay/TUTORIAL.md) | Build an orders table, catch a duplicate introduced by replay, trace its lineage, and validate late corrections | Git, uv, Python 3.13, terminal, browser. Beginner. | No model account. Scripted workers and real SQL execution. |
| [Standalone replay](orders-replay/README.md) | Compare append-only loading with a retry-safe model | Docker Compose, or the local dbt setup in the demo. Beginner. | No model account. |
| [Jaffle Shop sales model](../docs/JAFFLE_SHOP.md) | Gather requirements and design an order-grain sales model from four related tables | Git, uv, DuckDB, and ADE. Intermediate. | The SQL baseline runs without a model. To run ADE, configure a model or coding assistant. |
| [Run your own project](../docs/WALKTHROUGH.md) | Use ADE to plan, implement and review a change in your checkout | ADE plus a configured model or coding assistant. | Depends on your runner. |

The HTML workshop pages can be browsed on their own. Running the exercises requires the local terminal and dashboard.
