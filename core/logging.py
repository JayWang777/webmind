"""日志系统 —— 结构化日志 + request_id 请求级追踪 + 耗时统计

- setup_logging(): 初始化全局日志格式，每条日志自动带上当前请求的 request_id
- RequestLoggingMiddleware: 为每个请求生成 request_id，记录方法/路径/状态码/耗时
"""

import json
import logging
import time
import uuid
from contextvars import ContextVar

from starlette.middleware.base import BaseHTTPMiddleware

# 当前请求的 request_id（无请求上下文时为 "-"）
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")


class _RequestIdFilter(logging.Filter):
    """把当前 request_id 注入到每条日志记录"""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_ctx.get()
        return True


class _JsonFormatter(logging.Formatter):
    """JSON 格式日志，适合 Docker 环境由日志采集器（如 Loki、ELK）解析"""

    def format(self, record: logging.LogRecord) -> str:
        obj = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "request_id": getattr(record, "request_id", "-"),
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[0]:
            obj["exception"] = self.formatException(record.exc_info)
        return json.dumps(obj, ensure_ascii=False)


def setup_logging(level: str = "INFO", log_format: str = "text"):
    """初始化根日志

    Args:
        level: 日志级别 ("DEBUG" / "INFO" / "WARNING")
        log_format: "text" 本地可读格式 / "json" 结构化格式
    """
    handler = logging.StreamHandler()

    if log_format == "json":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s | %(levelname)-7s | %(request_id)s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    handler.addFilter(_RequestIdFilter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """为每个请求分配 request_id，并记录耗时与状态码"""

    def __init__(self, app):
        super().__init__(app)
        self.logger = logging.getLogger("webmind.request")

    async def dispatch(self, request, call_next):
        rid = uuid.uuid4().hex[:8]
        token = request_id_ctx.set(rid)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            cost_ms = (time.perf_counter() - start) * 1000
            self.logger.exception(
                "%s %s -> 异常 (%.1fms)", request.method, request.url.path, cost_ms
            )
            request_id_ctx.reset(token)
            raise

        cost_ms = (time.perf_counter() - start) * 1000
        self.logger.info(
            "%s %s -> %d (%.1fms)",
            request.method,
            request.url.path,
            response.status_code,
            cost_ms,
        )
        # 便于前端/排查，把 request_id 回写到响应头
        response.headers["X-Request-ID"] = rid
        request_id_ctx.reset(token)
        return response
