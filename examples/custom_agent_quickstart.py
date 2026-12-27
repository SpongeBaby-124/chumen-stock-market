"""第三方 Agent 零依赖接入楚门模拟市场最小示例。

不需要安装 `zhiheng-research`，只需实现 `decide(observation)` 即可在楚门匿名市场中回测。
运行方式：
    python examples/custom_agent_quickstart.py
"""
from __future__ import annotations

import asyncio
import json

from chumen import Decision, Observation, Target, WorldData, anonymize, run_standalone


class EqualWeightRebalanceAgent:
    """示例自定义 Agent：只使用当前观测到的 ret7d_closed 标的进行等权配置。"""

    def __init__(self, exposure: float = 0.8):
        self.exposure = exposure

    def decide(self, obs: Observation) -> Decision:
        candidates = sorted({
            f['subject'] for f in obs.evidence
            if f.get('metric') == 'ret7d_closed' and float(f['value']) > 0
        })
        if not candidates:
            return Decision('publish', '全市场无正动量标的，转空仓防守', target=[], why_better='回避下行风险')
        w = round(self.exposure / len(candidates), 6)
        targets = [Target(sym, w) for sym in candidates]
        return Decision(
            action='publish',
            reason=f'{obs.date} 等权配置 {len(targets)} 个正动量标的',
            target=targets,
            why_better='按正动量等权分散配置',
        )


def main() -> None:
    start_day = 20300
    days = 10
    raw_closes = {
        'BTCUSDT': {d: f'{60000.0 * (1.008 ** (d - (start_day - 15))):.2f}' for d in range(start_day - 15, start_day + days + 2)},
        'ETHUSDT': {d: f'{3000.0 * (0.996 ** (d - (start_day - 15))):.2f}' for d in range(start_day - 15, start_day + days + 2)},
        'SOLUSDT': {d: f'{150.0 * (1.012 ** (d - (start_day - 15))):.2f}' for d in range(start_day - 15, start_day + days + 2)},
    }
    news_rows = [
        dict(date='2025-07-31', title='Bitcoin surges above $100,000 in 2025年 as BlackRock expands ETF', source='News', link='https://example.com/1'),
    ]
    # 严格匿名化 + 相对日期（D001 起）
    anon_closes, anon_news, _, anon_uni, mapping = anonymize(
        raw_closes, news_rows, list(raw_closes), seed=7, strict_anon=True,
    )
    world = WorldData(
        anon_closes, anon_uni, news_rows=anon_news,
        aliased=True, strict_anon=True, start_day=start_day,
    )
    agent = EqualWeightRebalanceAgent(exposure=0.8)
    result = asyncio.run(run_standalone(anon_closes, start_day, days, agent, world=world, init_cash=1000.0))
    print('匿名映射数量:', len(mapping))
    print('运行摘要:', json.dumps(result['summary'], ensure_ascii=False, indent=2))
    print('首日成交样本:', result['fills'][:2])


if __name__ == '__main__':
    main()
