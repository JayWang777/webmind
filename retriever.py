import logging
import threading
import time

import chromadb

# 先导入 config：它在导入时设置 HF_ENDPOINT 镜像，必须早于 sentence_transformers
from config import settings

from sentence_transformers import SentenceTransformer

logger = logging.getLogger("webmind.retriever")

CHROMA_DIR = settings.chroma_dir
EMBEDDER = None  # 延迟加载模型
_EMBEDDER_LOCK = threading.Lock()


def _get_embedder():
    """延迟加载 embedding 模型（只加载一次，线程安全）"""
    global EMBEDDER
    if EMBEDDER is not None:
        return EMBEDDER
    with _EMBEDDER_LOCK:
        if EMBEDDER is None:  # 双重检查锁定
            logger.info(
                "首次加载 embedding 模型 %s（约 30MB，可能需要几分钟）...",
                settings.embed_model,
            )
            EMBEDDER = SentenceTransformer(settings.embed_model)
            logger.info("embedding 模型加载完成")
    return EMBEDDER


class Retriever:
    def __init__(self, collection_name: str = "webmind"):
        self.client = chromadb.PersistentClient(path=CHROMA_DIR)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},  # 用余弦相似度
        )

    def _embed(self, texts: list[str]) -> list[list[float]]:
        """用本地模型将文本转为向量"""
        model = _get_embedder()
        embeddings = model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()

    def add_documents(self, chunks: list[dict]):
        """将分块存入 ChromaDB"""
        texts = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        # 用时间戳确保 ID 不重复
        ids = [f"{m['source']}_{m['chunk_id']}_{time.time_ns()}" for m in metadatas]

        embeddings = self._embed(texts)
        self.collection.add(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )

    def query(
        self, question: str, top_k: int = 3, source: str | None = None
    ) -> list[dict]:
        """检索最相关的文档片段

        source: 可选，限定只搜索某个来源网页
        返回: [{"text": str, "source": str, "chunk_id": int}, ...]
        """
        embedding = self._embed([question])[0]
        kwargs = {"query_embeddings": [embedding], "n_results": top_k}
        if source:
            kwargs["where"] = {"source": source}
        results = self.collection.query(**kwargs)
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        result = []
        for i, d in enumerate(docs):
            item = {"text": d, "source": "", "chunk_id": 0}
            if i < len(metas) and metas[i]:
                item["source"] = metas[i].get("source", "")
                item["chunk_id"] = metas[i].get("chunk_id", 0)
            result.append(item)
        logger.info(
            "检索 top_k=%d source=%s 命中=%d段", top_k, source or "全部", len(result)
        )
        return result

    def remove_source(self, source: str):
        """删除指定来源的所有文档"""
        self.collection.delete(where={"source": source})

    def reset(self):
        """清空集合"""
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection.name,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return self.collection.count()

    def get_sources(self) -> list[str]:
        """返回已加载的所有网页地址"""
        results = self.collection.get()
        sources = set()
        for m in results.get("metadatas", []):
            if m and "source" in m:
                sources.add(m["source"])
        return sorted(sources)

    @property
    def is_empty(self) -> bool:
        return self.collection.count() == 0
