"""缓存层测试 —— mock Redis，不连真实服务"""

import json

from cache import (
    get_llm,
    get_retrieval,
    invalidate_source,
    make_llm_key,
    make_retrieval_key,
    set_llm,
    set_retrieval,
)


class TestCacheKeys:
    """缓存 key 生成（不需要 Redis，纯逻辑）"""

    def test_llm_key_不同输入不同key(self):
        k1 = make_llm_key("问题A", ["上下文"], None)
        k2 = make_llm_key("问题B", ["上下文"], None)
        assert k1 != k2

    def test_llm_key_相同输入相同key(self):
        k1 = make_llm_key("问题", ["上下文"], [("问", "答")])
        k2 = make_llm_key("问题", ["上下文"], [("问", "答")])
        assert k1 == k2

    def test_llm_key_历史不同key不同(self):
        k1 = make_llm_key("问题", ["上下文"], [("问A", "答A")])
        k2 = make_llm_key("问题", ["上下文"], [("问B", "答B")])
        assert k1 != k2

    def test_retrieval_key_不同来源不同key(self):
        k1 = make_retrieval_key("问题", "源A", 5)
        k2 = make_retrieval_key("问题", "源B", 5)
        assert k1 != k2

    def test_retrieval_key_相同输入相同key(self):
        k1 = make_retrieval_key("问题", None, 5)
        k2 = make_retrieval_key("问题", None, 5)
        assert k1 == k2


class TestCacheOperations:
    """缓存读写操作（依赖 mock_redis fixture）"""

    def test_get_llm_无redis时返回none(self):
        """Redis 不可用时 get_llm 应返回 None"""
        assert get_llm("llm:xxx") is None

    def test_set_llm_无redis时不报错(self):
        """Redis 不可用时 set_llm 应静默忽略"""
        set_llm("llm:xxx", "内容")
        # 不抛异常即可

    def test_set_retrieval_无redis时不报错(self):
        """Redis 不可用时 set_retrieval 应静默忽略"""
        set_retrieval("ret:xxx", [{"text": "test"}])
        # 不抛异常即可

    def test_llm_set_and_get(self, mock_redis):
        """正常写入后应能读取"""
        key = make_llm_key("问题", ["上下文"], None)
        set_llm(key, "缓存回答", 3600)
        # 验证调用了 setex，参数顺序正确
        mock_redis.setex.assert_called_once()
        args = mock_redis.setex.call_args
        assert args[0][0] == key  # name
        assert args[0][1] == 3600  # time（秒数）
        assert args[0][2] == "缓存回答"  # value

        # 模拟读取
        mock_redis.get.return_value = "缓存回答"
        result = get_llm(key)
        assert result == "缓存回答"

    def test_retrieval_set_and_get(self, mock_redis):
        """检索缓存写入后应能读取"""
        key = make_retrieval_key("问题", None, 5)
        docs = [{"text": "文档A", "source": "src"}]
        set_retrieval(key, docs, 300)
        # 验证 setex 参数顺序：name, time(秒), value(json串)
        mock_redis.setex.assert_called_once()
        args = mock_redis.setex.call_args
        assert args[0][0] == key
        assert args[0][1] == 300
        assert json.loads(args[0][2]) == docs

        # 模拟读取
        mock_redis.get.return_value = json.dumps(docs, ensure_ascii=False)
        result = get_retrieval(key)
        assert result == docs

    def test_get_retrieval_解析异常返回none(self, mock_redis):
        """缓存数据损坏时 get_retrieval 应返回 None"""
        mock_redis.get.return_value = "非json字符串{{{"
        result = get_retrieval("ret:xxx")
        assert result is None

    def test_invalidate_source(self, mock_redis):
        """invalidate_source 应扫描并删除匹配的 key"""
        mock_redis.scan_iter.return_value = ["ret:a", "ret:b"]
        mock_redis.get.side_effect = [
            json.dumps([{"source": "目标源", "text": "x"}]),
            json.dumps([{"source": "其他源", "text": "y"}]),
        ]
        invalidate_source("目标源")
        # 只删了 ret:a（包含目标源），ret:b 没删
        mock_redis.delete.assert_called_once_with("ret:a")


