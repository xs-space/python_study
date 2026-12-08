"""``utils`` 包：项目通用工具。

日志用法见 :mod:`utils.logger`。
"""

from utils.logger import (
    LogConfig,
    bind,
    configure,
    context,
    flush,
    get_logger,
    shutdown,
    setup_exception_hook,
    timer,
)

__all__ = [
    "LogConfig",
    "bind",
    "configure",
    "context",
    "flush",
    "get_logger",
    "shutdown",
    "setup_exception_hook",
    "timer",
]