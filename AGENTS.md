# Data Analyst (Gen AI) Build: Zippto Night Owl

You are the implementation agent for the Zippto Night Owl individual data analyst project. The workspace is Windows, Python 3.13 and about 8 GB RAM. Keep DuckDB to 512 MB and one thread, use `.tmp` for spills, and avoid full-table Pandas or heavyweight tools.

## Official definitions and questions
Night is [00:00,04:00) IST; launch begins at 2026-09-28 00:00 IST. The twelve official metrics are documented in `docs/METRIC_CONTRACT.md`. Every official answer uses cleaned delivered orders unless a question explicitly refers to raw data. Refund transactions are separate negative rows linked to an original order.

1. How many delivered orders are there after cleaning (all 16 weeks)?
2. Net GMV (GMV minus refunds) by city since launch, ranked.
3. Share of orders since launch that are night orders (%).
4. Average order value (GMV) of night and day orders since launch.
5. On-time % (delivered within promised minutes) for night and day orders since launch.
6. Contribution margin per order for night and day orders since launch, including store-nights with no orders.
7. Which city has the most negative contribution margin per night order?
8. Of customers with a night order since launch, what percentage placed two or more?
9. Refund rate (refunded GMV / GMV) for night and day orders since launch.
10. How many duplicate order rows were removed?
11. How many raw rows have timestamps in UTC?
12. Night orders per assigned user for free-delivery and control groups since launch, and percentage lift.

## Phase boundary
Phases 0-4 are authorized and implemented. Stop before Phase 5 experiment inference until the user approves. Dashboard, forecast, chatbot and final CFO memo remain out of scope. Refund interpretation A follows the literal cost sheet; B reduces the goods base by refunds. Always report both for Q6/Q7 because official refund accounting remains unspecified.

## Financial integrity
Use `src/finance.py` and its canonical `financial_ledger.parquet`; never invent a separate downstream margin formula. Preserve the full store-night calendar including empty nights. Sum order_count rather than ledger rows; allocated fixed costs are not causal treatment expenses. All twelve SQL queries are executed and independently verified by `scripts/run_analysis.py`. Run cleaning, analysis and pytest before publishing analytical changes. Use Decimal monetary totals and record tolerances. Commit genuine completed work and push the existing remote as authorized; never fabricate dates.

## Project architecture
- Source: user-supplied extracted v1.1 directory at the workspace root, immutable and excluded from Git.
- Cleaning: `src/clean.py`.
- Validation: `src/validate.py`.
- Runner: `scripts/run_pipeline.py`.
- Canonical delivered facts: `data/processed/cleaned_delivered_orders.parquet`.
- Dimensions and assignments: local Parquet in `data/processed/`.
- Audit outputs: `outputs/audit/`; row-level reconciliation and refund ID detail remain local.

## Integrity requirements
Preserve input hashes and row lineage. Every raw order/transaction row must receive one mutually exclusive ledger disposition; issue counts may overlap and must not be summed as removals. Never infer schema or financial meaning without evidence. Do not remove refunds because an ID repeats. Keep zero-order assigned users. Check all dimensions for join multiplication. Use canonical Parquet for future report, SQL and dashboard. Do not publish customer-level data. Never fabricate data, tests, AI errors, commits or observed resource measurements.

## Communication
Explain code and findings in simple English. Log actual AI errors and how they were verified in `docs/AI_JUDGMENT_LOG.md`. Maintain status and blockers in `docs/PROJECT_STATUS.md`. The local hard quality gate is `scripts/run_pipeline.py`; run `pytest` after it.

## Phase 5 authorization and delivery gate
Phase 5 is authorized. Stop before Phase 6 dashboard development. Every future completed phase MUST run its required pipelines/tests, inspect staged files for secrets and customer data, create a genuine descriptive commit, push origin/main automatically, fetch origin/main, and confirm local HEAD equals remote HEAD. No further commit/push approval is needed.
