"""BM25 关键词检索

从 ChromaDB 中读取全部文档文本，构建 BM25 索引。
支持中文分词（简单二元分词），检索时返回 source 和 chunk_id。

BM25 索引在模块级缓存，仅在文档数量变化时重建。
"""

import logging
import re
from typing import Optional

from rank_bm25 import BM25Okapi

from retriever import Retriever

logger = logging.getLogger("webmind.bm25")

# 模块级 BM25 缓存（避免每个请求全量重建）
_BM25_CACHE: dict[str, object] = {"index": None, "doc_count": 0}


def _tokenize(text: str) -> list[str]:
    """简单中文分词：按字符二元组 + 英文单词拆分"""
    # 英文单词
    tokens = re.findall(r"[a-zA-Z]+", text)
    # 中文二元组
    chinese_chars = re.findall(r"[一-鿿]", text)
    for i in range(len(chinese_chars) - 1):
        tokens.append(chinese_chars[i] + chinese_chars[i + 1])
    return [t.lower() for t in tokens if t]


class BM25Retriever:
    """BM25 检索器，构建索引后支持 query 检索"""

    def __init__(self):
        retriever = Retriever()
        current_count = retriever.collection.count()

        # 缓存命中且文档数量未变 → 跳过重建
        global _BM25_CACHE
        if (
            _BM25_CACHE["index"] is not None
            and _BM25_CACHE["doc_count"] == current_count
        ):
            self._documents = _BM25_CACHE.get("documents", [])
            self._metadatas = _BM25_CACHE.get("metadatas", [])
            self._ids = _BM25_CACHE.get("ids", [])
            self._bm25 = _BM25_CACHE["index"]
            self._index_built = True
            logger.debug("BM25 索引缓存命中，跳过重建（%d 篇）", current_count)
            return

        data = retriever.collection.get()
        self._documents = data.get("documents", []) or []
        self._metadatas = data.get("metadatas", []) or []
        self._ids = data.get("ids", []) or []

        # 构建 BM25 索引
        tokenized_corpus = [_tokenize(d) for d in self._documents]
        self._bm25 = BM25Okapi(tokenized_corpus)
        self._index_built = True

        # 更新缓存
        _BM25_CACHE["index"] = self._bm25
        _BM25_CACHE["doc_count"] = current_count
        _BM25_CACHE["documents"] = self._documents
        _BM25_CACHE["metadatas"] = self._metadatas
        _BM25_CACHE["ids"] = self._ids
        logger.info("BM25 索引构建完成，共 %d 篇文档", len(self._documents))

    def query(
        self, question: str, top_k: int = 3, source: Optional[str] = None
    ) -> list[dict]:
        """BM25 检索，返回格式与 Retriever.query 一致"""
        tokenized_query = _tokenize(question)
        if not tokenized_query:
            return []

        scores = self._bm25.get_scores(tokenized_query)
        # 按分数降序排列
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)

        results = []
        for idx, score in ranked:
            if score == 0:
                continue
            meta = self._metadatas[idx] if idx < len(self._metadatas) else {}
            doc_source = meta.get("source", "") if meta else ""
            if source and doc_source != source:
                continue
            results.append(
                {
                    "text": self._documents[idx],
                    "source": doc_source,
                    "chunk_id": meta.get("chunk_id", 0) if meta else 0,
                    "_score": score,
                    "_rank": len(results) + 1,
                }
            )
            if len(results) >= top_k:
                break

        logger.info(
            "BM25 检索 top_k=%d source=%s 命中=%d段",
            top_k,
            source or "全部",
            len(results),
        )
        return results

    @property
    def count(self) -> int:
        return len(self._documents)
