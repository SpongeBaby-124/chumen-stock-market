# 楚门的股市（`chumen-stock-market`）

[English](./README.md)

**独立、零必选依赖的通用 AI 模拟市场回测与评测框架**。支持资产匿名化、合成干预新闻、严格时点可见事实、部分成交顺延与完整审计回放。

## 两种使用模式

1. **独立考场模式（默认，`dependencies = []`）**：无需安装 `zhiheng-research` 或任何 LLM SDK，任何第三方 AI Agent 实现 `AgentAdapter.decide(obs)`（或普通同步/异步 callable）即可直接接入盲测。
2. **与知衡联合模式（可选 `[zhiheng]` extra）**：通过 `chumen.adapters.zhiheng` 延迟导入并桥接 `zhiheng-research` 的 `ResearchEngine` 与 SQLite `Ledger` 编排内核。

## 安装

```bash
# 独立安装（零外部必选依赖）
pip install -e .

# 可选：联合知衡编排内核与模型 SDK
pip install -e ".[zhiheng,model]"

# 开发与代码检查
pip install -e ".[dev]"
```

## 快速上手：第三方 Agent 零依赖接入

```python
import asyncio
from chumen import Decision, Observation, Target, run_standalone

class MyAgent:
    def decide(self, obs: Observation) -> Decision:
        syms = sorted({f['subject'] for f in obs.evidence if f['metric'] == 'ret7d_closed'})
        if not syms:
            return Decision('wait', '暂无数据')
        return Decision('publish', '配置标的', target=[Target(syms[0], 0.5)], why_better='示例')
```

直接运行完整示例与 CLI：

```bash
python examples/custom_agent_quickstart.py
chumen --help
chumen demo --days 10
```

## 独立 CLI 与脚本

- `chumen demo --days 10`：零依赖内置合成市场演示。
- `chumen baselines ...`：运行 `scripts/run_rule_baselines.py`（零依赖 `zhiheng`）。
- `chumen audit <run_dir>`：运行 `scripts/decision_audit.py`（零依赖 `zhiheng`）。
- `scripts/ablation_report.py`：权重/选股消融对照（零依赖 `zhiheng`）。
- `scripts/run_regime_bench.py`：跨市场体制离线基准（未装 `zhiheng` 时自动跳过 `QuantCoreStrategy` 对比项）。
- `scripts/run_truman.py`：大模型实跑入口（需安装 `[zhiheng,model]`）。
- `scripts/prepare_windows_dataset.py` 与 `scripts/r5_*.py`：窗口数据集准备与 R5 隔离验证脚本（已由知衡统一归口至本仓库）。

## 数据目录规则

优先读取环境变量 `CHUMEN_DATA`，未设置时默认回退到仓库根目录下的 `data/`。

## 运行测试

```bash
python -B -m unittest discover -s tests -v
```

未安装 `zhiheng-research` 时，全部独立单测 100% 通过；依赖 `zhiheng` 的联调用例会在独立环境下自动跳过，并在双仓联合环境 / CI 的 `with-zhiheng` 任务中完整执行。

## 开源协议

见 [LICENSE](./LICENSE)。
