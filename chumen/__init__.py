"""楚门的股市（Chumen Stock Market）：独立通用 AI 模拟市场回测与评测框架。

默认零外部必选依赖，可评测任意第三方 Agent（实现 `AgentAdapter` 或普通 callable）；
安装可选依赖 `chumen-stock-market[zhiheng]` 后可联合驱动 `zhiheng-research` 编排内核。
"""
from .broker import compute_orders
from .interventions import (
    AMBIGUOUS_TICKERS,
    anonymize,
    apply_price_paths,
    make_fake_coins,
    normalize_strict_series,
    strict_sanitize_text,
    synthetic_news,
)
from .protocol import (
    AgentAdapter,
    Decision,
    Fact,
    Fill,
    Observation,
    PortfolioSnapshot,
    Target,
    Ticket,
    encode,
)
from .simworld import (
    DAY_MS,
    FEE,
    SimMarket,
    build_world,
    get_data_dir,
    load_closes,
    run_standalone,
    run_world,
)
from .worlddata import WorldData

__version__ = '0.2.0'

__all__ = [
    '__version__',
    # 协议与通用适配契约
    'AgentAdapter',
    'Decision',
    'Fact',
    'Fill',
    'Observation',
    'PortfolioSnapshot',
    'Target',
    'Ticket',
    'encode',
    # 独立算单与模拟运行时
    'compute_orders',
    'DAY_MS',
    'FEE',
    'SimMarket',
    'WorldData',
    'build_world',
    'get_data_dir',
    'load_closes',
    'run_standalone',
    'run_world',
    # 干预与匿名化
    'AMBIGUOUS_TICKERS',
    'anonymize',
    'apply_price_paths',
    'make_fake_coins',
    'normalize_strict_series',
    'strict_sanitize_text',
    'synthetic_news',
]
