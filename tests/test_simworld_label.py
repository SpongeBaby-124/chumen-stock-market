"""Label convention for sim-market ret7d facts and suspension valuation."""
import asyncio
from decimal import Decimal
import tempfile
import unittest

from chumen.protocol import Decision, Target
from chumen.simworld import DAY_MS, SimMarket, _build_ret_fact, run_world


class Ret7dLabelTests(unittest.TestCase):
    def setUp(self):
        self.day = 20347  # 2025-09-16 UTC
        self.closes = {'SYM': {d: f'{2.0 + (d - self.day) * 0.01:.8f}'
                               for d in range(self.day - 10, self.day + 3)}}

    def test_window_uses_closed_days_and_is_available_next_utc_midnight(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = SimMarket(self.closes, tmp)
            now_ms = (self.day + 1) * DAY_MS  # 2025-09-17 00:00:00 UTC
            obs = m.window_return('SYM', window=7, now_ms=now_ms)
            self.assertEqual(obs['end_time'], now_ms - 1)
            self.assertEqual(obs['available_ms'], now_ms)
            self.assertEqual(obs['window_start_ms'], (self.day - 7) * DAY_MS)
            expected = (Decimal(self.closes['SYM'][self.day]) /
                        Decimal(self.closes['SYM'][self.day - 7]) - 1).quantize(Decimal('0.00000001'))
            self.assertEqual(obs['value'], expected)

            f = _build_ret_fact(obs, dict(metric='ret7d_closed', sources=['sim-market', 'world']))
            self.assertEqual(f.available, (self.day + 1) * 24)
            self.assertEqual(f.id, 'ret7d:SYM:2025-09-17')
            self.assertEqual(f.expires, f.available + 72)
            self.assertEqual(f.value, format(expected, 'f'))

    def test_id_date_is_availability_date_not_close_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = SimMarket(self.closes, tmp)
            obs = m.window_return('SYM', window=7, now_ms=(self.day + 1) * DAY_MS)
            f = _build_ret_fact(obs, dict(metric='ret7d_closed', sources=['sim-market', 'world']))
            self.assertTrue(f.id.endswith(':2025-09-17'))
            self.assertFalse(f.id.endswith(':2025-09-16'))

    def test_missing_earlier_close_is_rejected(self):
        closes = {'SYM': {d: '1.0' for d in range(self.day - 5, self.day + 1)}}
        with tempfile.TemporaryDirectory() as tmp:
            m = SimMarket(closes, tmp)
            with self.assertRaisesRegex(RuntimeError, 'no data at day'):
                m.window_return('SYM', window=7, now_ms=(self.day + 1) * DAY_MS)

    def test_suspended_position_uses_last_known_price_instead_of_zero(self):
        d0 = self.day
        closes = {
            'AAAUSDT': {d: '100.0' for d in range(d0 - 15, d0 + 6) if d != d0 + 2},
            'BBBUSDT': {d: '100.0' for d in range(d0 - 15, d0 + 6)},
        }
        called = {'n': 0}

        async def planner(ctx):
            called['n'] += 1
            if called['n'] == 1:
                return Decision('publish', 'buy', target=[Target('AAAUSDT', 0.8)], why_better='buy A')
            return Decision('wait', 'hold')

        out = asyncio.run(run_world(closes, d0, 4, planner=planner, init_cash=1000.0))
        equities = [row['equity'] for row in out['daily']]
        self.assertTrue(all(eq > 950.0 for eq in equities), f'停牌日净值异常归零: {equities}')


if __name__ == '__main__':
    unittest.main()
