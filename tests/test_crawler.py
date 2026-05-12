import pytest
from crawler import crawl


def test_crawl_returns_text():
    """给定一个真实网页，应返回非空纯文本"""
    url = "https://example.com"
    text = crawl(url)
    assert isinstance(text, str)
    assert len(text) > 0
    # Example.com 页面包含 "Example Domain"
    assert "Example" in text


def test_crawl_invalid_url():
    """无效 URL 应抛出 ValueError"""
    with pytest.raises(ValueError, match="无法访问"):
        crawl("https://this-domain-does-not-exist-12345.com")


def test_crawl_empty_content():
    """无正文的网页应抛出 ValueError"""
    # httpbin.org/status/200 返回 200 状态码但无正文内容
    with pytest.raises(ValueError, match="没有可提取"):
        crawl("https://httpbin.org/status/200")
