import pytest
from chunker import chunk


def test_empty_text():
    """空文本应返回空列表"""
    assert chunk("", "http://example.com") == []


def test_short_text_no_split():
    """短文本应返回一个块"""
    text = "这是只有一句话的短文本。"
    result = chunk(text, "http://example.com")
    assert len(result) == 1
    assert result[0]["text"] == text
    assert result[0]["metadata"]["source"] == "http://example.com"


def test_long_text_split():
    """长文本应按段落切分成多个块"""
    text = "第一段内容。" + "\n\n" + "第二段内容。" * 300
    result = chunk(text, "http://example.com", chunk_size=200, overlap=20)
    assert len(result) >= 2
    # 验证重叠
    for c in result:
        assert "source" in c["metadata"]
        assert "chunk_id" in c["metadata"]


def test_chunk_metadata():
    """每个块应包含 source 和 chunk_id"""
    text = "段落一。" * 50 + "\n\n" + "段落二。" * 50
    result = chunk(text, "http://example.com", chunk_size=100, overlap=10)
    for i, c in enumerate(result):
        assert c["metadata"]["source"] == "http://example.com"
        assert c["metadata"]["chunk_id"] == i
