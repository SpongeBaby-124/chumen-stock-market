"""楚门可选外部框架适配层（默认不导入任何可选依赖）。"""
from .zhiheng import is_zhiheng_available, require_zhiheng, run_with_zhiheng

__all__ = ['is_zhiheng_available', 'require_zhiheng', 'run_with_zhiheng']
