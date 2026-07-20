"""文件解析测试 —— 真实测试文件，不 mock"""

from pathlib import Path

import pytest

from reader import read_file

FIXTURES = Path(__file__).parent / "fixtures"


class TestTxt:
    def test_utf8(self):
        text = read_file(str(FIXTURES / "sample.txt"))
        assert "测试文本文件" in text
        assert "多行内容" in text

    def test_unsupported_format(self):
        with pytest.raises(ValueError, match="不支持的文件格式"):
            read_file(str(FIXTURES / "sample.jpg"))


class TestMarkdown:
    def test_md(self):
        text = read_file(str(FIXTURES / "sample.md"))
        assert "标题" in text
        assert "列表项一" in text


class TestHtml:
    def test_html_extracts_body(self):
        text = read_file(str(FIXTURES / "sample.html"))
        assert "测试标题" in text
        assert "正文第一段" in text
        # nav 和 footer 应被移除
        assert "导航链接" not in text
        assert "页脚信息" not in text


class TestDocx:
    def test_docx_paragraphs(self):
        text = read_file(str(FIXTURES / "sample.docx"))
        assert "测试段落一" in text
        assert "测试段落二" in text

    def test_docx_tables(self):
        text = read_file(str(FIXTURES / "sample.docx"))
        assert "行1列1" in text
        assert "行2列2" in text


class TestPptx:
    def test_pptx_slides(self):
        text = read_file(str(FIXTURES / "sample.pptx"))
        assert "第一页标题" in text
        assert "第二页内容" in text
