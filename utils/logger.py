"""日志记录器：控制台 + 滚动文件，支持上下文绑定字段。

    from utils import configure, LogConfig, get_logger, timer

    configure(LogConfig(level="DEBUG", log_dir="logs"))
    log = get_logger("rag")
    with timer("embedding", log):
        log.info("done")
"""

from __future__ import annotations

import logging
import logging.handlers
import sys
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

_LEVELS = {"DEBUG": logging.DEBUG, "INFO": logging.INFO, "WARNING": logging.WARNING,
           "ERROR": logging.ERROR, "CRITICAL": logging.CRITICAL}

_RESERVED = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {
    "asctime", "message",
}

_extra: ContextVar[dict[str, Any]] = ContextVar("utils.logger.extra", default={})


@dataclass
class LogConfig:
    level: str | int = "INFO"
    log_dir: str | Path = "logs"
    name: str = "app"
    fmt: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    datefmt: str = "%Y-%m-%d %H:%M:%S"
    encoding: str = "utf-8"
    max_bytes: int = 10 * 1024 * 1024
    backup_count: int = 5
    console: bool = True
    console_fmt: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

    @property
    def logging_level(self) -> int:
        return _LEVELS[self.level] if isinstance(self.level, str) else int(self.level)

    @property
    def file_path(self) -> Path:
        return Path(self.log_dir) / f"{self.name}.log"


class _Formatter(logging.Formatter):
    """在常规格式后追加上下文绑定字段与 ``extra=`` 传入的字段。"""

    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        extra = {k: v for k, v in vars(record).items() if k not in _RESERVED}
        if extra:
            text += " | " + " ".join(f"{k}={v}" for k, v in extra.items())
        return text


def _level_name(level: int) -> str:
    return logging.getLevelName(level)


def _make_handler(formatter: _Formatter, stream=None,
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
    root.setLevel(cfg.logging_level)

    root.addHandler(_make_handler(_Formatter(cfg.console_fmt, cfg.datefmt),
                                  stream=sys.stderr, encoding=cfg.encoding))
    if cfg.console is False:
        root.handlers.clear()
        root.addHandler(_make_handler(_Formatter(cfg.fmt, cfg.datefmt),
                                      stream=logging.NullHandler()))
    root.addHandler(_make_handler(
        _Formatter(cfg.fmt, cfg.datefmt), path=cfg.file_path,
        encoding=cfg.encoding, max_bytes=cfg.max_bytes, backup_count=cfg.backup_count,
    ))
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


def context(**fields: Any):
    """``bind`` 的装饰器形式，同时支持 ``with``。

        @context(run_id="a1")
        def work(): ...
    """

    @contextmanager
    def _cm() -> Iterator[None]:
        with bind(**fields):
            yield

    def _decorate(func):
        if isinstance(func.__code__.co_count := 0, int):  # placeholder, replaced below
            pass
        return func

    # 真正的装饰逻辑放在这里，避免上面的占位分支
    def decorate(func):
        import functools

        if func.__dict__.get("__wrapped_by_context__"):
            return func

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            with bind(**fields):
                return func(*args, **kwargs)

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            with bind(**fields):
                return await func(*args, **kwargs)

        import inspect

        wrapper = async_wrapper if inspect.iscoroutinefunction(func) else sync_wrapper
        wrapper.__wrapped_by_context__ = True  # type: ignore[attr-defined]
        return wrapper

    class _ContextDecorator:
        def __call__(self, func):
            return decorate(func)

        def __enter__(self):
            return self

    # 用 bind 的 contextmanager 实现 with 语义
    return _Context() if False else _ContextDecoratorOrCM(fields)


class _ContextDecoratorOrCM:
    """同时充当装饰器与上下文管理器的调用对象。"""

    def __init__(self, fields: dict[str, Any]):
        self._fields = fields

    def __call__(self, func):
        import functools
        import inspect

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
        wrapper.__wrapped_by_context__ = True  # type: ignore[attr-defined]
        return wrapper

    @contextmanager
    def _cm(self) -> Iterator[None]:
        with bind(**self._fields):
            yield

    def __enter__(self):
        return self._cm().__enter__()

    def __exit__(self, *exc):
        return self._cm().__exit__(*exc)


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