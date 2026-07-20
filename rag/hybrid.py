"""混合检索 —— RRF (Reciprocal Rank Fusion) 融合引擎

整合向量检索 + BM25 检索结果，用 RRF 算法重新排序。
"""

import logging
from typing import Optional

from retriever import Retriever
from rag.bm25 import BM25Retriever

logger = logging.getLogger("webmind.hybrid")

RRF_K = 60  # RRF 平滑参数，经验值


class HybridRetriever:
    """混合检索器：向量 + BM25 → RRF 融合 → 重排"""

    def __init__(self):
        self._vector = Retriever()
        self._bm25 = BM25Retriever()

    def query(
        self,
        question: str,
        top_k: int = 3,
        source: Optional[str] = None,
        vector_top_k: int = 20,
        bm25_top_k: int = 20,
    ) -> list[dict]:
        """混合检索

        Args:
            question: 查询文本
            top_k: 最终返回结果数
            source: 可选，限定来源
            vector_top_k: 向量检索取的 top 数
            bm25_top_k: BM25 检索取的 top 数

        Returns:
            [{"text": str, "source": str, "chunk_id": int, "_score": float, "_rank": int}, ...]
        """
        # 双路召回
        vector_results = self._vector.query(question, top_k=vector_top_k, source=source)
        bm25_results = self._bm25.query(question, top_k=bm25_top_k, source=source)

        # RRF 融合（以 source+chunk_id 为键去重，同一片段在向量和 BM25 中都出现时合并分数）
        rrf_scores: dict[str, float] = {}
        doc_map: dict[str, dict] = {}

        for rank_i, r in enumerate(vector_results, 1):
            dedup_key = f"{r.get('source', '')}:{r.get('chunk_id', '')}"
            rank_val = r.get("_rank", rank_i)
            rrf_scores[dedup_key] = rrf_scores.get(dedup_key, 0) + 1.0 / (
                RRF_K + rank_val
            )
            if dedup_key not in doc_map:
                doc_map[dedup_key] = r

        for rank_i, r in enumerate(bm25_results, 1):
            dedup_key = f"{r.get('source', '')}:{r.get('chunk_id', '')}"
            rank_val = r.get("_rank", rank_i)
            rrf_scores[dedup_key] = rrf_scores.get(dedup_key, 0) + 1.0 / (
                RRF_K + rank_val
            )
            if dedup_key not in doc_map:
                doc_map[dedup_key] = r

        # 按 RRF 分数降序，取 top_k
        sorted_ids = sorted(rrf_scores, key=lambda x: rrf_scores[x], reverse=True)

        results = []
        for rank, did in enumerate(sorted_ids[:top_k], 1):
            doc = dict(doc_map[did])
            doc["_score"] = round(rrf_scores[did], 4)
            doc["_rank"] = rank
            results.append(doc)

        logger.info(
            "混合检索(RRF) 向量=%d段 BM25=%d段 融合后=%d段",
            len(vector_results),
            len(bm25_results),
            len(results),
        )
        return results
