"""Rerank 重排 —— 基于 bge-reranker 交叉编码器

对候选文档进行精排，提升 top-3 检索质量。
延迟加载模型（首次调用时才下载 ~1GB）。
"""

import logging
import os
from typing import Optional

from config import settings

os.environ.setdefault("HF_ENDPOINT", settings.hf_endpoint)

logger = logging.getLogger("webmind.rerank")

_RERANKER = None

# 使用 CrossEncoder API（sentence-transformers 已安装）
RERANK_MODEL = "BAAI/bge-reranker-base"


def _load_model():
    global _RERANKER
    if _RERANKER is not None:
        return

    logger.info("正在加载 reranker 模型 %s（约 1GB，仅首次下载）...", RERANK_MODEL)
    from sentence_transformers import CrossEncoder

    _RERANKER = CrossEncoder(RERANK_MODEL, max_length=512)
    logger.info("reranker 模型加载完成")


def rerank(
    query: str,
    candidates: list[dict],
    top_k: int = 3,
) -> list[dict]:
    """对候选文档进行交叉编码重排

    Args:
        query: 查询文本
        candidates: 候选文档列表，每项含 text 字段
        top_k: 重排后返回条数

    Returns:
        按相关性降序排列的候选文档（带 _rerank_score）
    """
    if not candidates:
        return []

    _load_model()

    texts = [c["text"] for c in candidates]
    scores = _RERANKER.rank(query, texts, return_documents=False, top_k=len(candidates))

    for i, s in enumerate(scores):
        idx = s["corpus_id"]
        # CrossEncoder.rank 可能返回 numpy 类型，显式转 Python 原生类型
        score_val = float(round(s["score"], 4))
        candidates[idx]["_rerank_score"] = score_val

    # 按重排分数降序
    result = sorted(candidates, key=lambda x: x.get("_rerank_score", 0), reverse=True)

    # 更新排名
    for r, doc in enumerate(result[:top_k], 1):
        doc["_rank"] = r

    result = result[:top_k]
    logger.info("Rerank 重排 %d→%d 段", len(candidates), len(result))
    return result


def rerank_hybrid(
    hybrid_results: list[dict],
    question: str,
    top_k: int = 3,
) -> list[dict]:
    """对混合检索结果做最终重排"""
    if not hybrid_results:
        return []
    candidate_pool = hybrid_results[:10]
    return rerank(question, candidate_pool, top_k=top_k)
