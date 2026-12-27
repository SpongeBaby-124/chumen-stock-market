"""楚门的股市（Chumen Stock Market）独立命令行入口。

提供零外部依赖的常用子命令：
  chumen demo        在内置合成市场上跑通一个第三方 AgentAdapter 示例
  chumen baselines   调用 scripts/run_rule_baselines.py 跑无 LLM 规则基线
  chumen audit       调用 scripts/decision_audit.py 对已完成 run 目录做决策审计
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
from pathlib import Path
import sys

from .protocol import Decision, Observation, Target
from .simworld import run_standalone

ROOT = Path(__file__).resolve().parent.parent


def _load_script(name: str):
    script_path = ROOT / 'scripts' / f'{name}.py'
    if not script_path.exists():
        raise SystemExit(f'找不到脚本: {script_path}')
    spec = importlib.util.spec_from_file_location(name, script_path)
    if spec is None or spec.loader is None:
        raise SystemExit(f'无法加载脚本: {script_path}')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _DemoMomentumAgent:
    """内置示例 Agent：按 7 日收益选最强标的半仓持有。"""

    def decide(self, observation: Observation) -> Decision:
        best_sym, best_ret = None, None
        for f in observation.evidence:
            if f.get('metric') != 'ret7d_closed':
                continue
            val = float(f['value'])
            if best_ret is None or val > best_ret:
                best_sym, best_ret = f['subject'], val
        if best_sym is None or (best_ret is not None and best_ret <= 0):
            return Decision('publish', '无正动量标的，保持空仓', target=[], why_better='避免下行风险')
        return Decision(
            'publish',
            f'选择 7 日收益最高标的 {best_sym}',
            target=[Target(best_sym, 0.5)],
            why_better=f'{best_sym} ret7d={best_ret:.4f} 居首',
        )


def cmd_demo(args: argparse.Namespace) -> None:
    d0 = 20000
    days = max(3, int(args.days))
    closes = {
        'AAAUSDT': {d: f'{100.0 * (1.01 ** (d - (d0 - 15))):.4f}' for d in range(d0 - 15, d0 + days + 2)},
        'BBBUSDT': {d: f'{100.0 * (0.995 ** (d - (d0 - 15))):.4f}' for d in range(d0 - 15, d0 + days + 2)},
    }
    out = asyncio.run(run_standalone(
        closes, d0, days, _DemoMomentumAgent(),
        init_cash=float(args.init_cash), fee=float(args.fee),
    ))
    print(json.dumps(out['summary'], ensure_ascii=False, indent=2))


def cmd_baselines(args: argparse.Namespace) -> None:
    mod = _load_script('run_rule_baselines')
    argv = ['run_rule_baselines.py'] + list(args.script_args)
    old_argv = sys.argv
    try:
        sys.argv = argv
        mod.main()
    finally:
        sys.argv = old_argv


def cmd_audit(args: argparse.Namespace) -> None:
    mod = _load_script('decision_audit')
    argv = ['decision_audit.py'] + list(args.script_args)
    old_argv = sys.argv
    try:
        sys.argv = argv
        mod.main()
    finally:
        sys.argv = old_argv


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog='chumen', description='楚门的股市 · 独立 AI 模拟市场回测与评测 CLI')
    sub = p.add_subparsers(dest='cmd', required=True)

    d = sub.add_parser('demo', help='在内置合成市场上零依赖运行示例 Agent')
    d.add_argument('--days', type=int, default=10, help='模拟天数（默认 10）')
    d.add_argument('--init-cash', type=float, default=1000.0, help='初始资金（默认 1000）')
    d.add_argument('--fee', type=float, default=0.001, help='单边手续费率（默认 0.001）')
    d.set_defaults(func=cmd_demo)

    b = sub.add_parser('baselines', help='运行无 LLM 规则基线评测（透传参数给 scripts/run_rule_baselines.py）')
    b.add_argument('script_args', nargs=argparse.REMAINDER)
    b.set_defaults(func=cmd_baselines)

    a = sub.add_parser('audit', help='执行逐笔决策审计（透传参数给 scripts/decision_audit.py）')
    a.add_argument('script_args', nargs=argparse.REMAINDER)
    a.set_defaults(func=cmd_audit)
    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == '__main__':
    main()
