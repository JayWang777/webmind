import os
import chromadb
from dotenv import load_dotenv
import requests

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
EMBEDDING_MODEL = "deepseek-embedding"  # DeepSeek 的 embedding 模型名
CHAT_MODEL = "deepseek-chat"            # DeepSeek 的对话模型名（llm.py 也会用）
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")


class Retriever:
    def __init__(self, collection_name: str = "webmind"):
        self.client = chromadb.PersistentClient(path=CHROMA_DIR)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},  # 用余弦相似度
        )

    def _embed(self, texts: list[str]) -> list[list[float]]:
        """调用 DeepSeek Embedding API"""
        if not DEEPSEEK_API_KEY:
            raise ValueError("请在 .env 文件中配置 DEEPSEEK_API_KEY")

        resp = requests.post(
            f"{DEEPSEEK_BASE_URL}/v1/embeddings",
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": EMBEDDING_MODEL,
                "input": texts,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        return [item["embedding"] for item in data["data"]]

    def add_documents(self, chunks: list[dict]):
        """将分块存入 ChromaDB"""
        texts = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        ids = [f"{m['source']}_{m['chunk_id']}" for m in metadatas]

        embeddings = self._embed(texts)
        self.collection.add(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )

    def query(self, question: str, top_k: int = 3) -> list[str]:
        """检索最相关的文档片段"""
        embedding = self._embed([question])[0]
        results = self.collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
        )
        # results["documents"] 是 list[list[str]]
        docs = results.get("documents", [[]])[0]
        return docs if docs else []

    def reset(self):
        """清空集合"""
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection.name,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return self.collection.count()

    @property
    def is_empty(self) -> bool:
        return self.collection.count() == 0
