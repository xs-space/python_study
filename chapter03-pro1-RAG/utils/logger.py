"""日志记录器：控制台 + 滚动文件，支持上下文绑定字段。

    from utils import configure, LogConfig, get_logger, timer

    configure(LogConfig(level="DEBUG", log_dir="logs"))
    log = get_logger("rag")
    with timer("embedding", log):
        log.info("done")
"""

from __future__ import annotations

import functools
import inspect
import logging
import logging.handlers
import sys
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}

_RESERVED = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {
    "asctime",
    "message",
}

_extra: ContextVar[dict[str, Any]] = ContextVar("utils.logger.extra", default={})


@dataclass
class LogConfig:
    level: str | int = "INFO"
    log_dir: str | Path = "logs"
    name: str = "app"
    fmt: str = ("[%(asctime)s] [%(levelname)s] | %(process)d | %(thread)d | "
                "%(filename)s.%(funcName)s:%(lineno)d - %(message)s")
    datefmt: str = "%Y-%m-%d %H:%M:%S"
    encoding: str = "utf-8"
    max_bytes: int = 10 * 1024 * 1024
    backup_count: int = 5
    console: bool = True

    @property
    def logging_level(self) -> int:
        return _LEVELS[self.level] if isinstance(self.level, str) else int(self.level)

    @property
    def file_path(self) -> Path:
        return Path(self.log_dir) / f"{self.name}.log"


class _Formatter(logging.Formatter):
    """去掉文件名扩展名，并追加上下文绑定字段与 ``extra=`` 传入的字段。"""

    def format(self, record: logging.LogRecord) -> str:
        # Python 3.12 起 LogRecord.filename 保留了扩展名
        if record.filename.endswith(".py"):
            record.filename = record.filename[:-3]
        text = super().format(record)
        fields = {**_extra.get(),
                  **{k: v for k, v in vars(record).items() if k not in _RESERVED}}
        if fields:
            text += " | " + " ".join(f"{k}={v}" for k, v in fields.items())
        return text


def _handler(formatter: logging.Formatter, stream=None,
             path: Path | None = None, *, encoding: str = "utf-8",
             max_bytes: int = 0, backup_count: int = 0) -> logging.Handler:
    if path is None:
        handler = logging.StreamHandler(stream or sys.stderr)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.handlers.RotatingFileHandler(
            path, maxBytes=max_bytes, backupCount=backup_count, encoding=encoding,
        )
    handler.setFormatter(formatter)
    return handler


def configure(config: LogConfig | None = None) -> logging.Logger:
    """配置根 logger。可重复调用，后一次覆盖前一次的 handler。"""
    cfg = config or LogConfig()
    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()
    root.setLevel(cfg.logging_level)

    formatter = _Formatter(cfg.fmt, cfg.datefmt)
    if cfg.console:
        root.addHandler(_handler(formatter, stream=sys.stderr))
    root.addHandler(
        _handler(formatter, path=cfg.file_path, encoding=cfg.encoding,
                 max_bytes=cfg.max_bytes, backup_count=cfg.backup_count)
    )
    logging.captureWarnings(True)
    return root


def get_logger(name: str = __name__) -> logging.Logger:
    """获取 logger；首次调用时按默认配置自动初始化。"""
    if not logging.getLogger().handlers:
        configure()
    return logging.getLogger(name)


@contextmanager
def bind(**fields: Any) -> Iterator[None]:
    """在当前上下文中追加日志字段，退出时恢复。"""
    token = _extra.set({**_extra.get(), **fields})
    try:
        yield
    finally:
        _extra.reset(token)


class _Context:
    """``bind`` 的另一种用法：既可作装饰器，也可作 ``with``。

        @context(run_id="a1")
        def work(): ...

        with context(run_id="a1"):
            ...
    """

    def __init__(self, fields: dict[str, Any]):
        self._fields = fields

    def __call__(self, func):
        if inspect.iscoroutinefunction(func):
            @functools.wraps(func)
            async def wrapper(*args, **kwargs):
                with bind(**self._fields):
                    return await func(*args, **kwargs)
        else:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                with bind(**self._fields):
                    return func(*args, **kwargs)
        return wrapper

    @contextmanager
    def _scoped(self) -> Iterator[None]:
        with bind(**self._fields):
            yield

    def __enter__(self):
        self._cm = self._scoped()
        return self._cm.__enter__()

    def __exit__(self, *exc_info):
        return self._cm.__exit__(*exc_info)


def context(**fields: Any) -> Any:
    return _Context(fields)


@contextmanager
def timer(message: str, logger: logging.Logger | None = None,
          level: int = logging.INFO) -> Iterator[None]:
    """记录代码块耗时。"""
    log = logger or get_logger()
    start = time.perf_counter()
    log.log(level, "%s started", message)
    try:
        yield
    finally:
        log.log(level, "%s took %.3fs", message, time.perf_counter() - start)


def flush() -> None:
    for handler in logging.getLogger().handlers:
        handler.flush()


def shutdown() -> None:
    root = logging.getLogger()
    flush()
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()


def setup_exception_hook(logger: logging.Logger | None = None) -> None:
    """记录未捕获异常到日志后再交给默认 hook。"""
    log = logger or get_logger("unhandled")
    default_hook = sys.excepthook

    def hook(exc_type, exc, tb):
        log.exception("未捕获异常", exc_info=(exc_type, exc, tb))
        default_hook(exc_type, exc, tb)

    sys.excepthook = hook