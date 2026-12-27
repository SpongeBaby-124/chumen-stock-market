# Changelog

## 0.2.0 (2026-12-27)

### Architecture & Decoupling
- **Zero required dependencies**: Removed hard dependency on `zhiheng-research`; `dependencies = []`.
- Added `chumen/protocol.py` (`Fact`, `Target`, `Decision`, `Ticket`, `Observation`, `PortfolioSnapshot`, `Fill`, `AgentAdapter` Protocol) using stdlib only.
- Added `chumen/broker.py` with independent `Decimal`-based `compute_orders`.
- Added `chumen/adapters/zhiheng.py` as lazy optional bridge (`chumen-stock-market[zhiheng]`).
- Added standalone runtime in `chumen/simworld.py` (`run_standalone` and default `run_world(..., use_zhiheng_engine=False)`).
- Added CLI entry point `chumen` (`demo`, `baselines`, `audit`).
- Added `chumen/py.typed`, `examples/custom_agent_quickstart.py`, standalone & integration `tests/`, and dual-job GitHub Actions CI.
- Migrated R5/window-preparation scripts and `docs/r5-fix.md` from `zhiheng-research` into this repository as the single source of truth for simulation/evaluation.

### Engineering Fixes
- `simworld.py`: `strict_anon` internal clock shift to relative ticks; `stale_prices` now flags unheld suspended assets without injecting stale tradable prices; `get_macro()` includes market breadth and correlation facts; unique `fill_id` per fill; `world.start_day` restored on exit.
- `worlddata.py`: `mkt_avg_corr_30d` aligned on common trading days; fixed `qv_ratio` for dead coins with zero volume.
- `interventions.py`: expanded ecosystem entity redaction and added `strict_sanitize_text` (including Chinese `YYYY年`, `FY2025`, quarterly years, and bare price anchors).
- `scripts/`: `ablation_report.py` buy-order proportional scaling; `run_rule_baselines.py` `sim_day` compatibility; `decision_audit.py` `date` field; `run_truman.py` `review_every` relative day fix and lazy `zhiheng` imports.
