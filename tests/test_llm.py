"""LLM 模块测试 —— mock requests.post，不调真实 API"""

from unittest.mock import MagicMock, patch

import pytest

from llm import ask_llm, rewrite_question


class TestRewriteQuestion:
    """Query 改写（纯逻辑，不调 API 时直接返回原问题）"""

    def test_无历史时不改写(self):
        result = rewrite_question("你好", None)
        assert result == "你好"

    def test_空历史时不改写(self):
        result = rewrite_question("你好", [])
        assert result == "你好"


class TestAskLlm:
    """ask_llm 正常路径与异常路径"""

    def test_返回内容(self, mock_llm_response):
        answer = ask_llm("问题", ["文档内容"])
        assert answer == "模拟回答"
        mock_llm_response.assert_called_once()

    def test_api抛出异常(self):
        with patch("llm.requests.post") as mock_post:
            mock_post.side_effect = Exception("网络错误")
            with pytest.raises(Exception, match="网络错误"):
                ask_llm("问题", ["文档"])

    def test_api返回非200(self):
        with patch("llm.requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.raise_for_status.side_effect = Exception("401 Unauthorized")
            mock_post.return_value = mock_resp
            with pytest.raises(Exception):
                ask_llm("问题", ["文档"])

    def test_缓存命中时不调api(self, mock_llm_response):
        """先设缓存，再调用 ask_llm，应跳过 API"""
        from cache import make_llm_key, set_llm

        key = make_llm_key("缓存问题", ["缓存上下文"], None)
        set_llm(key, "来自缓存")

        with patch("cache.get_client") as mock_get_client:
            mock_redis = MagicMock()
            mock_redis.get.return_value = "来自缓存"
            mock_get_client.return_value = mock_redis

            answer = ask_llm("缓存问题", ["缓存上下文"])
            assert answer == "来自缓存"
            # API 没有被调用
            mock_llm_response.assert_not_called()

    def test_无apikey时报错(self):
        with patch("llm.DEEPSEEK_API_KEY", ""):
            with pytest.raises(ValueError, match="请在 .env 文件中配置"):
                ask_llm("问题", ["文档"])
