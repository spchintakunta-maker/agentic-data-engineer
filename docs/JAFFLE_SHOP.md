# Design a retail sales model with ADE

A finance team needs daily sales totals it can reconcile to the orders feed. Merchandising also wants product activity. The same order can contain several items, so a report that joins all four source tables and sums order totals can overstate sales.

Use dbt Labs’ fictional Jaffle Shop data. The steps below download four CSV files from a pinned revision. [Dataset and provenance](https://github.com/dbt-labs/jaffle-shop-data/tree/87154139ff1c5af2c522da4e14e38b502541823e).

This exercise uses a [configured model or coding assistant](HARNESSES.md). Questions, wording, and run times depend on your runner. You can run the DuckDB baseline on its own and browse the guide without a model.

| CSV | Row grain | Join |
|---|---|---|
| `raw_orders` | One row per order | `customer` → customer `id` |
| `raw_items` | One row per order item | `order_id` → order `id` |
| `raw_products` | One row per product SKU | Item `sku` → product `sku` |
| `raw_customers` | One row per customer | Customer `id` → order `customer` |

## Prepare the inputs

From an ADE checkout, follow the [installation guide](GETTING_STARTED.md) and configure your runner. Activate the environment so `ade` is available when you change directories. Use a fresh terminal if you previously configured the scripted orders workshop.

```bash
source .venv/bin/activate
export JAFFLE_LAB="$(mktemp -d)"
cd "$JAFFLE_LAB"
mkdir data
dataset=https://raw.githubusercontent.com/dbt-labs/jaffle-shop-data/87154139ff1c5af2c522da4e14e38b502541823e/jaffle-data
for table in raw_orders raw_items raw_products raw_customers; do
  curl -fLsS "$dataset/$table.csv" -o "data/$table.csv" || break
done
```

Run the baseline from the lab folder. It measures the source, then counts rows and sums `order_total` after joining the four CSVs. The totals are in the source's integer monetary units.

```bash
uv run --no-project --with duckdb==1.4.3 python - <<'PY'
import duckdb

db = duckdb.connect()
for name in ("orders", "items", "products", "customers"):
    db.execute(f"create view {name} as select * from read_csv_auto('data/raw_{name}.csv')")
print("Order baseline:", db.execute("select count(*), sum(order_total) from orders").fetchone())
print("Joined totals:", db.execute("""
    select count(*), sum(o.order_total)
    from orders o
    join items i on o.id = i.order_id
    join products p on i.sku = p.sku
    join customers c on o.customer = c.id
""").fetchone())
PY
```

| Check | Rows | Sum of `order_total` |
|---|---:|---:|
| Source order headers | 63,148 | 66,038,193 |
| After joining to items, products, and customers | 90,183 | 157,213,635 |

Each item can repeat its order's total. Keep the source counts and totals for the design review.

## Start the project and run intake

From the ADE checkout, start a dashboard with the lab as its source. Using a separate projects directory lets you keep this work apart from the scripted workshop.

```bash
export ADE_SOURCE_ROOT="$JAFFLE_LAB"
export ADE_PROJECTS_ROOT="$JAFFLE_LAB/projects"
ade serve --port 0
```

Open the address printed by ADE. Click **New project** and use this request:

> Design a DuckDB SQL pipeline over the four synthetic Jaffle Shop CSVs for daily sales reconciliation and product activity. Start by asking me to confirm report grain, the revenue definition, and how to handle orders with multiple items or missing dimension rows. Use the table keys shown below and record those decisions in the requirements artifact before proposing a design. Keep order totals at order grain. Make the query usable locally and give me a separate reconciliation query I can run before validation approval.
>
> Tables: raw_orders (id, customer, ordered_at, subtotal, tax_paid, order_total), raw_items (id, order_id, sku), raw_products (sku, name, type, price), raw_customers (id, name). Input files are under data/. Ignore extra source columns.

In **Workflow**, click **Run until input needed**. During intake, the coordinator records questions. A waiting question appears under **Waiting for your input**. Click the question to open **Questions**, type or select an answer, and click **Submit answer**. Return to **Workflow** and run again. If a runner skips a material question, keep requirements approval open and send the coordinator a clarification through **Talk to your coordinator**.

Use these answers for the first run:

- **Grain:** one row per order for finance. Report item counts by product separately.
- **Metric:** sum `order_total` in its source units and use the date in `ordered_at` as recorded. Product list price is useful context for product analysis.
- **Missing dimensions:** retain the finance order and report unmatched keys. Keep customer names out of the published outputs.

## Check each stop before resuming

| Dashboard stop | Where to look | Approve when |
|---|---|---|
| **Requirements** | Latest coordinator artifact in **Workflow → Requirements** | It records the agreed grains, metric, date, and handling of missing keys. |
| **Design** | Architect's final artifact in **Workflow → Design** | Order items have their own grain. Any item metrics joined back to orders are aggregated to one row per order first. |
| **Task plan** | Planner artifact in **Workflow → Task plan** | A reviewer checks the generated SQL version and the independent reconciliation. |
| **Validation** | Versioned SQL and test artifacts | Running the SQL locally preserves order IDs and the order-date totals. Confirm unmatched keys and inspect duplicate checks. |
| **Release** | Pipeline guide and evidence | The artifacts specify how to rerun the SQL and what was verified against the source. |

At each gate, click **Approve** for that stage, enter your reason, and click **Continue** in the dialog. Then click **Continue to …** and **Run until input needed**. Use the local DuckDB session to execute the generated SQL against the CSVs. Record the actual output via coordinator feedback or an artifact review. ADE's managed workspace tools can write and inspect SQL, and the baseline above gives you an independent check before accepting claims about this dataset.

[Back to the demo catalog](../demos/README.md) · [Review and approval guide](REVIEW_AND_MEMORY.md)
