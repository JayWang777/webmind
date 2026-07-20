"""Redis 缓存层 —— LLM 响应缓存 + 检索结果缓存

依赖于 config.settings 中的 Redis 配置。
Redis 不可用时静默降级，不影响正常运行。
"""

import hashlib
import json
import logging
from typing import Any, Optional

logger = logging.getLogger("webmind.cache")

_redis = None


def get_client() -> Optional[Any]:
    """获取 Redis 客户端（懒加载，首次调用才连接）"""
    global _redis
    if _redis is not None:
        return _redis

    try:
        import redis as _redis_module

        from config import settings

        _redis = _redis_module.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            db=settings.redis_db,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        _redis.ping()
        logger.info(
            "Redis 连接成功 %s:%d/%d",
            settings.redis_host,
            settings.redis_port,
            settings.redis_db,
        )
    except Exception as e:
        logger.warning("Redis 不可用 (%s)，缓存降级为穿透", e)
        _redis = None

    return _redis


def _hash(obj: Any) -> str:
    """SHA256 取前 16 位 hex 作为短 hash"""
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


# ── LLM 响应缓存 ──────────────────────────────────


def make_llm_key(question: str, context_texts: list[str], history: list) -> str:
    """生成 LLM 缓存 key"""
    raw = [question, context_texts, history[-5:] if history else []]
    return f"llm:{_hash(raw)}"


def get_llm(key: str) -> Optional[str]:
    """取 LLM 缓存"""
    client = get_client()
    if not client:
        return None
    try:
        return client.get(key)
    except Exception:
        return None


def set_llm(key: str, content: str, ttl: int = 3600):
    """写 LLM 缓存"""
    client = get_client()
    if not client:
        return
    try:
        client.setex(key, ttl, content)
    except Exception:
        pass


# ── 检索结果缓存 ──────────────────────────────────


def make_retrieval_key(question: str, source: Optional[str], top_k: int) -> str:
    """生成检索缓存 key"""
    return f"ret:{_hash([question, source, top_k])}"


def get_retrieval(key: str) -> Optional[list[dict]]:
    """取检索缓存"""
    client = get_client()
    if not client:
        return None
    try:
        data = client.get(key)
        return json.loads(data) if data else None
    except Exception:
        return None


def set_retrieval(key: str, docs: list[dict], ttl: int = 300):
    """写检索缓存"""
    client = get_client()
    if not client:
        return
    try:
        client.setex(key, ttl, json.dumps(docs, ensure_ascii=False))
    except Exception:
        pass


def invalidate_source(source: str):
    """清空某个来源关联的检索缓存"""
    client = get_client()
    if not client:
        return
    try:
        for key in client.scan_iter(match="ret:*"):
            cached = client.get(key)
            if cached:
                try:
                    docs = json.loads(cached)
                    if any(d.get("source") == source for d in docs):
                        client.delete(key)
                except (json.JSONDecodeError, TypeError):
                    pass
    except Exception:
        pass
