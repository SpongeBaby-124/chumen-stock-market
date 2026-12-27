"""R5 与消融脚本集成测试。核心部分零依赖 zhiheng；需要 zhiheng.llm 的联调用 skipUnless 标记。"""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

from chumen.protocol import Decision, Target

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'


@contextmanager
def _scripts_on_path():
    s = str(SCRIPTS)
    added = s not in sys.path
    if added:
        sys.path.insert(0, s)
    try:
        yield
    finally:
        if added and s in sys.path:
            sys.path.remove(s)


def _import_script(name: str):
    with _scripts_on_path():
        return importlib.import_module(name)


def write_jsonl(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')


def build_run_dir(tmp, init_cash=1000.0):
    prices = {100: (10.0, 20.0), 101: (11.0, 22.0), 102: (11.0, 22.0), 103: (11.0, 22.0)}
    ev, seq = [], [0]

    def add(kind, data):
        seq[0] += 1
        ev.append(dict(seq=seq[0], kind=kind, data=data))

    add('OPEN', dict(cfg=dict(universe=['AAA', 'BBB']), tick=100 * 24))
    contexts = {}
    for d, (pa, pb) in prices.items():
        acct = dict(cash=1000.0, positions={}, prices={'AAA': pa, 'BBB': pb}, equity=1000.0,
                    as_of=(d + 1) * 24, open_orders=[])
        add('ACCOUNT', acct)
        for sym, val in (('AAA', '0.10'), ('BBB', '0.05')):
            add('FACT', dict(id=f'ret7d:{sym}:{d}', subject=sym, metric='ret7d_closed', value=val,
                             available=(d + 1) * 24, expires=(d + 1) * 24 + 72, replaces=None))
        contexts[d] = dict(
            as_of=(d + 1) * 24, evidence=[], previous='AAA_SECRET_PREVIOUS', account=acct,
            memory=dict(
                day=d, date=str(d), equity=1000.0,
                bench=dict(ew_pct=1.0, your_pct=9.9, excess_vs_ew_pct=8.9, btc_pct=5.0),
                positions={'AAA': 0.9}, cash_pct=10.0, peak_equity=1000.0, drawdown_pct=0.0,
                history=[], news_archive=[], note='n',
                decisions_recent=[dict(day=d - 1, why_better='A_SECRET_REASON')],
                fills_recent=[dict(day=d - 1, symbol='AAA', side='buy', qty=99, price=1)],
            ),
        )
    dec_rows = [
        dict(day=100, action='publish', target=[dict(symbol='AAA', weight=0.5), dict(symbol='BBB', weight=0.5)]),
        dict(day=101, action='wait', target=None),
        dict(day=102, action='publish', target=[]),
        dict(day=103, action='wait', target=None),
    ]
    for r in dec_rows:
        if r['action'] == 'publish':
            add('ROUND', dict(base=0, context=contexts[r['day']], decision=dict(action='publish', target=r['target'])))
    write_jsonl(tmp / 'ledger.jsonl', ev)
    write_jsonl(tmp / 'decisions.jsonl', dec_rows)
    (tmp / 'summary.json').write_text(json.dumps(dict(init_cash=init_cash)), encoding='utf-8')
    return tmp


class AblationTests(unittest.TestCase):
    def test_uses_init_cash_and_cross_symbol_ret7d(self):
        ab = _import_script('ablation_report')
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = build_run_dir(Path(tmp), init_cash=500.0)
            rep = ab.build_report(run_dir)
            self.assertEqual(set(rep), {'run', 'weight_ability', 'selection_ability', 'portfolios'})
            self.assertTrue(400 < rep['portfolios']['ai']['final'] < 650)
        facts = [dict(id='a', subject='AAA', value='0.1', available=24, expires=100, replaces=None),
                 dict(id='b', subject='BBB', value='0.2', available=48, expires=None, replaces=None),
                 dict(id='c', subject='AAA', value='0.3', available=48, expires=None, replaces='a')]
        self.assertEqual(ab.live_ret7d(facts, 48), {'AAA': 0.3, 'BBB': 0.2})
        self.assertEqual(ab.live_ret7d(facts, 120), {'BBB': 0.2, 'AAA': 0.3})
        expired = [dict(id='a', subject='AAA', value='0.1', available=24, expires=60, replaces=None)]
        self.assertEqual(ab.live_ret7d(expired, 60), {})


class R5StandaloneValidationTests(unittest.TestCase):
    def test_r5_experiment_validates_nonfinite_and_strips_jobs(self):
        r5 = _import_script('r5_experiment')
        bad_nan = Decision('publish', 'r', target=[Target('A', float('nan'))], why_better='w')
        self.assertTrue(r5.validate_d(bad_nan, ['A'], 0.5))
        base = dict(
            as_of=100, account={}, jobs=[{'key': 'secret'}],
            evidence=[dict(id='1', metric='worker_report', value='leak'),
                      dict(id='2', metric='ret7d_closed', value='0.1')],
            memory=dict(day=1, date='d', bench=dict(ew_pct=0, btc_pct=9), history=[],
                        decisions_recent=[{'x': 1}], fills_recent=[{'x': 1}]),
        )
        d_ctx = r5.build_d_ctx(base, r5.SimAccount(100.0), {}, 100.0, [], [])
        self.assertEqual(d_ctx['jobs'], [])
        self.assertFalse(any(e.get('metric') == 'worker_report' for e in d_ctx['evidence']))


@unittest.skipUnless(importlib.util.find_spec('zhiheng'), 'optional zhiheng-research extra not installed')
class R5WithZhihengTests(unittest.TestCase):
    def test_d_group_uses_its_own_account_and_clears_with_a(self):
        r5 = _import_script('r5_experiment')
        payloads = []

        class FakeAgent:
            async def run(self, payload):
                payloads.append(json.loads(payload))
                tg = [Target('AAA', 0.6), Target('BBB', 0.4)]
                return SimpleNamespace(output=Decision('publish', 'r', target=tg, why_better='w', rejudge_if=''))

        with tempfile.TemporaryDirectory() as tmp:
            run_dir = build_run_dir(Path(tmp))
            with mock.patch('zhiheng.llm.make_agent', return_value=FakeAgent()):
                rows = asyncio.run(r5.run_d(run_dir, model='m', base_url='u'))
            self.assertEqual(len(payloads), 1)
            ctx = payloads[0]
            raw = json.dumps(ctx)
            self.assertNotIn('A_SECRET_REASON', raw)
            self.assertNotIn('AAA_SECRET_PREVIOUS', raw)
            self.assertNotIn('btc_pct', raw)
            self.assertEqual(ctx['account']['cash'], 1000.0)
            self.assertEqual(ctx['account']['positions'], {})
            cleared = [r for r in rows if r['day'] == 102][0]
            self.assertTrue(cleared['valid'] and cleared['cleared'])
            self.assertEqual(cleared['target'], [])
            rep, res, _ = r5.build_report(run_dir, run_dir / 'd_decisions.jsonl')
            self.assertTrue(rep['d_replay_check']['ok'], rep['d_replay_check'])
            for g in ('A', 'B', 'C', 'D'):
                self.assertEqual(res[g]['daily'][-1]['positions'], {})
            self.assertTrue(any(f['side'] == 'sell' for f in res['D']['fills']))


if __name__ == '__main__':
    unittest.main()
