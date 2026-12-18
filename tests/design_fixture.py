"""A complete scripted document for tests that exercise design approval."""

SPEC = """# Technical specification

## Review summary
Approve an isolated orders model keyed by order ID.

## Requirements and scope
Keep one row per source order. Billing and order fulfillment are outside this change.

## Architecture and change impact
The model reads the delivery table and supplies the revenue report. The report keeps its current grain.

## Interfaces and data contracts
The output contains a unique order ID and a non-null amount. The fixture uses whole dollars.

## Data and control flow
Load both deliveries in order. Apply each delivery in a transaction and read the resulting snapshot.

## Decisions and tradeoffs
Use keyed writes because repeating an append can create a second row for the same order.

## Operations, risks, and open items
Preserve the prior committed snapshot if a delivery fails. The orders pipeline owner handles replay.

## Validation plan
Run both deliveries and replay the second one. Compare the published rows with the two source records and expect $120 in revenue.
"""
