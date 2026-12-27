# Chumen Stock Market (`chumen-stock-market`)

[中文说明](./README.zh.md)

**Standalone, zero-dependency AI simulated market harness** for blind-testing trading/research agents under asset anonymization, synthetic news interventions, and point-in-time facts.

## Two Usage Modes

1. **Standalone arena (default, zero external dependencies)**: Evaluate any custom Python Agent (implementing `AgentAdapter.decide(obs)` or a plain callable) without installing `zhiheng-research` or any LLM SDK.
2. **Paired with `zhiheng-research` (`[zhiheng]` extra)**: Drive the `zhiheng.engine.ResearchEngine` + SQLite `Ledger` orchestrator through the lazy adapter `chumen.adapters.zhiheng`.

## Installation

```bash
# Standalone mode (dependencies = [])
pip install -e .

# Optional: integrate with zhiheng-research and LLM SDK
pip install -e ".[zhiheng,model]"

# Development & lint
pip install -e ".[dev]"
```

## Quick Start (Custom Third-Party Agent)

```python
import asyncio
from chumen import Decision, Observation, Target, run_standalone

class MyAgent:
    def decide(self, obs: Observation) -> Decision:
        syms = sorted({f['subject'] for f in obs.evidence if f['metric'] == 'ret7d_closed'})
        if not syms:
            return Decision('wait', 'no data')
        return Decision('publish', 'pick leader', target=[Target(syms[0], 0.5)], why_better='demo')

# See examples/custom_agent_quickstart.py for a complete runnable demo with strict anonymization
```

Run the quickstart and CLI smoke test:

```bash
python examples/custom_agent_quickstart.py
chumen --help
chumen demo --days 10
```

## Standalone CLI & Scripts

- `chumen demo --days 10`: Zero-dependency synthetic market demo.
- `chumen baselines ...`: Runs `scripts/run_rule_baselines.py` (no `zhiheng` required).
- `chumen audit <run_dir>`: Runs `scripts/decision_audit.py` (no `zhiheng` required).
- `scripts/ablation_report.py`: Weight vs. selection ablation (no `zhiheng` required).
- `scripts/run_regime_bench.py`: Cross-regime benchmark (skips `QuantCoreStrategy` gracefully if `zhiheng` is not installed).
- `scripts/run_truman.py`: Full LLM-driven simulation (requires `[zhiheng,model]`).

## Data Directory Resolution

Data paths resolve dynamically from `CHUMEN_DATA` environment variable, falling back to `<repo>/data/`.

## Testing

```bash
python -B -m unittest discover -s tests -v
```

Standalone tests pass without `zhiheng-research`. Tests requiring `zhiheng` are automatically skipped when the optional extra is not installed and executed in the `with-zhiheng` CI job.

## License

See [LICENSE](./LICENSE).
