"""楚门独立安装、公开 API、自定义第三方 AgentAdapter 与 CLI 测试。"""
from __future__ import annotations

import asyncio
import importlib.util
import io
from contextlib import redirect_stdout
import json
from pathlib import Path
import re
import unittest

import chumen
from chumen import (
    AgentAdapter,
    Decision,
    Observation,
    Target,
    WorldData,
    anonymize,
    compute_orders,
    run_standalone,
)
from chumen.adapters import is_zhiheng_available, require_zhiheng, run_with_zhiheng
from chumen.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent


class DummyThirdPartyAgent:
    """完全不依赖 zhiheng 的第三方自定义 Agent。"""

    def __init__(self):
        self.seen_dates: list[str] = []

    def decide(self, obs: Observation) -> Decision:
        self.seen_dates.append(obs.date)
        cands = sorted({f['subject'] for f in obs.evidence if f.get('metric') == 'ret7d_closed'})
        if not cands:
            return Decision('wait', '暂无数据')
        return Decision(
            action='publish',
            reason=f'{obs.date} 配置首选',
            target=[Target(cands[0], 0.5)],
            why_better='测试自定义 Agent',
        )


class StandalonePackageTests(unittest.TestCase):
    def test_version_matches_pyproject_and_public_api(self):
        toml = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
        m = re.search(r'^version\s*=\s*"([^"]+)"', toml, re.M)
        self.assertIsNotNone(m)
        self.assertEqual(chumen.__version__, m.group(1))
        for name in chumen.__all__:
            self.assertTrue(hasattr(chumen, name), f'missing export: {name}')

    def test_broker_compute_orders_standalone(self):
        res = compute_orders(
            [dict(symbol='AAA', weight=0.5), dict(symbol='ZZZ', weight=0.5)],
            dict(cash=100.0, positions={}, prices={'AAA': 1.0, 'ZZZ': 1.0}, equity=200.0),
        )
        self.assertEqual(res['errors'], [])
        qty = {o['symbol']: o['qty'] for o in res['orders']}
        self.assertEqual(set(qty), {'AAA', 'ZZZ'})
        self.assertLess(abs(qty['AAA'] - qty['ZZZ']), 1e-3)
        self.assertGreaterEqual(res['cash_after'], -1e-6)

    def test_custom_agent_adapter_runs_without_zhiheng(self):
        agent = DummyThirdPartyAgent()
        self.assertIsInstance(agent, AgentAdapter)
        d0 = 20100
        closes = {
            'BTCUSDT': {d: str(100.0 + (d - d0) * 0.5) for d in range(d0 - 15, d0 + 8)},
            'ETHUSDT': {d: str(50.0 + (d - d0) * 0.2) for d in range(d0 - 15, d0 + 8)},
        }
        news = [dict(date='2025-01-10', title='Bitcoin surges above $100,000 in 2025年 FY2025', source='News', link='http://x')]
        ac, an, _, au, _ = anonymize(closes, news, list(closes), strict_anon=True)
        world = WorldData(ac, au, news_rows=an, aliased=True, strict_anon=True, start_day=d0)
        out = asyncio.run(run_standalone(ac, d0, 4, agent, world=world, init_cash=1000.0))
        self.assertEqual(out['summary']['engine'], 'standalone')
        self.assertEqual(out['summary']['decisions'], 4)
        self.assertEqual(agent.seen_dates, ['D001', 'D002', 'D003', 'D004'])
        self.assertTrue(out['fills'])
        self.assertTrue(all('fill_id' in f for f in out['fills']))

    def test_cli_demo_runs(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            cli_main(['demo', '--days', '5'])
        summary = json.loads(buf.getvalue())
        self.assertEqual(summary['days'], 5)
        self.assertEqual(summary['engine'], 'standalone')

    def test_optional_zhiheng_adapter_behavior(self):
        has_zh = importlib.util.find_spec('zhiheng') is not None
        self.assertEqual(is_zhiheng_available(), has_zh)
        if not has_zh:
            with self.assertRaisesRegex(ImportError, r'chumen-stock-market\[zhiheng\]'):
                require_zhiheng()
        else:
            d0 = 20100
            closes = {'AAAUSDT': {d: '100.0' for d in range(d0 - 15, d0 + 6)}}

            async def planner(ctx):
                return Decision('publish', 'buy', target=[Target('AAAUSDT', 0.4)], why_better='test')

            out = asyncio.run(run_with_zhiheng(closes, d0, 3, planner=planner, init_cash=1000.0))
            self.assertEqual(out['summary']['engine'], 'zhiheng')
            self.assertTrue(out['fills'])


if __name__ == '__main__':
    unittest.main()
