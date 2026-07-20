"""共享测试夹具与 mock

使用方式：测试函数参数里声明需要的 fixture 名称即可
（如 def test_xxx(mock_redis): ...）
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


# ── cache 模块 mock ──────────────────────────────

@pytest.fixture
def mock_redis():
    """mock Redis 客户端，cache.get_client() 返回一个 MagicMock"""
    mock_client = MagicMock()
    mock_client.get.return_value = None
    with patch("cache.get_client", return_value=mock_client):
        yield mock_client


# ── LLM 模块 mock ─────────────────────────────────

@pytest.fixture
def mock_llm_response():
    """mock requests.post，返回一次 LLM 响应"""
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": "模拟回答"}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
    }
    with patch("llm.requests.post") as mock_post:
        mock_post.return_value = mock_resp
        yield mock_post


# ── Retriever 模块 mock ───────────────────────────

@pytest.fixture
def mock_chroma():
    """mock chromadb.PersistentClient + _get_embedder，避免真实加载模型和数据库"""
    # mock ChromaDB 客户端和集合
    mock_collection = MagicMock()
    mock_collection.count.return_value = 0
    mock_collection.query.return_value = {
        "documents": [[]],
        "metadatas": [[]],
        "distances": [[]],
    }
    mock_collection.get.return_value = {"documents": [], "metadatas": [], "ids": []}

    mock_client = MagicMock()
    mock_client.get_or_create_collection.return_value = mock_collection

    # mock embedding 模型
    mock_model = MagicMock()
    mock_model.encode.return_value = np.array([[0.1, 0.2], [0.3, 0.4]])

    patcher_client = patch("retriever.chromadb.PersistentClient", return_value=mock_client)
    patcher_embed = patch("retriever._get_embedder", return_value=mock_model)

    patcher_client.start()
    patcher_embed.start()
    yield mock_collection
    patcher_embed.stop()
    patcher_client.stop()
