# Contributing to Chumen Stock Market

感谢关注楚门的股市（`chumen-stock-market`）！本仓库是独立、零必选依赖的通用 AI 模拟市场回测与评测框架。

## 设计原则

1. **核心零耦合**：`chumen/` 与核心 `scripts/`（`ablation_report.py`、`decision_audit.py`、`run_rule_baselines.py`）不得强依赖 `zhiheng-research` 或外部 LLM SDK。
2. **模型中立考场**：模拟器只提供可验证的时点事实与严格匿名化环境，不替被测 Agent 暗中改写或否决合法决策。
3. **可选集成**：与 `zhiheng-research` 的桥接代码统一放在 `chumen/adapters/zhiheng.py`，采用延迟导入。

## 本地开发与自测

```bash
# 1. 独立模式（零依赖）
python -m pip install -e ".[dev]"
ruff check chumen scripts tests examples
python -B -m unittest discover -s tests -v
chumen demo --days 5
python examples/custom_agent_quickstart.py

# 2. 与 zhiheng-research 联合模式
python -m pip install -e "../zhiheng-research[model]"
python -m pip install -e ".[model,dev]"
python -B -m unittest discover -s tests -v
```

## 提交规范

- 提交信息简洁描述改动范围（如 `fix(interventions): ...`、`feat(cli): ...`）。
- 涉及匿名化、时点可见性、账本结算或算单的修改必须附带离线确定性单元测试。
