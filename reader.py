"""文件解析模块 —— 支持 PDF、Word、PPT、HTML、Markdown、纯文本"""

from pathlib import Path


def read_file(filepath: str) -> str:
    """读取文件内容。根据后缀自动选择解析方式。

    支持: .pdf / .docx / .pptx / .html / .txt / .md
    返回: 纯文本内容
    """
    path = Path(filepath)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return _read_pdf(filepath)
    elif suffix == ".docx":
        return _read_docx(filepath)
    elif suffix == ".pptx":
        return _read_pptx(filepath)
    elif suffix == ".html":
        return _read_html(filepath)
    elif suffix in (".txt", ".md", ".markdown"):
        return _read_text(filepath)
    else:
        raise ValueError(f"不支持的文件格式: {suffix}")


def _read_pdf(filepath: str) -> str:
    """从 PDF 提取文本和表格"""
    import pdfplumber

    parts = []
    with pdfplumber.open(filepath) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            page_parts = []

            # 提取文本
            text = page.extract_text()
            if text:
                page_parts.append(text)

            # 提取表格并转 Markdown
            tables = page.extract_tables()
            if tables:
                for table in tables:
                    if table and len(table) > 0:
                        md = _table_to_markdown(table)
                        if md:
                            page_parts.append(md)

            if page_parts:
                parts.append(f"第{i}页\n\n" + "\n\n".join(page_parts))

    if not parts:
        raise ValueError("PDF 文件中没有可提取的文本内容")
    return "\n\n---\n\n".join(parts)


def _read_docx(filepath: str) -> str:
    """从 Word (.docx) 提取文本和表格"""
    from docx import Document

    doc = Document(filepath)
    parts = []

    # 提取段落
    para_texts = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            para_texts.append(text)
    if para_texts:
        parts.append("\n".join(para_texts))

    # 提取表格
    for table in doc.tables:
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append(cells)
        md = _table_to_markdown(rows)
        if md:
            parts.append(md)

    result = "\n\n---\n\n".join(parts)
    if not result.strip():
        raise ValueError("Word 文件中没有可提取的文本内容")
    return result


def _read_pptx(filepath: str) -> str:
    """从 PowerPoint (.pptx) 提取文本"""
    from pptx import Presentation

    prs = Presentation(filepath)
    parts = []

    for i, slide in enumerate(prs.slides, 1):
        slide_parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                text = shape.text_frame.text.strip()
                if text:
                    slide_parts.append(text)

            if shape.has_table:
                table = shape.table
                rows = []
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    rows.append(cells)
                md = _table_to_markdown(rows)
                if md:
                    slide_parts.append(md)

        if slide_parts:
            parts.append(f"第{i}页\n\n" + "\n\n".join(slide_parts))

    if not parts:
        raise ValueError("PPT 文件中没有可提取的文本内容")
    return "\n\n---\n\n".join(parts)


def _read_html(filepath: str) -> str:
    """从本地 HTML 文件提取正文文本（复用爬虫的提取逻辑）"""
    from bs4 import BeautifulSoup

    with open(filepath, "r", encoding="utf-8") as f:
        resp_text = f.read()

    soup = BeautifulSoup(resp_text, "html.parser")

    # 移除无关元素
    for tag in soup(["script", "style", "nav", "footer", "noscript"]):
        tag.decompose()

    # 提取标题
    title = ""
    h1 = soup.find("h1")
    if h1:
        t = h1.get_text(strip=True)
        if t and len(t) > 2:
            title = t

    # 提取正文
    from crawler import _find_main_content, _extract_text

    main = _find_main_content(soup, filepath)
    content = _extract_text(main)

    if not content.strip():
        raise ValueError("HTML 文件中没有可提取的正文内容")

    parts = []
    if title:
        parts.append(f"标题：{title}")
    parts.append(content)
    return "\n\n---\n\n".join(parts)


def _table_to_markdown(table: list[list[str | None]]) -> str:
    """将二维表格转为 Markdown 表格"""
    if not table:
        return ""
    # 清理 None 值
    rows = [[str(c) if c is not None else "" for c in row] for row in table]
    rows = [r for r in rows if any(c.strip() for c in r)]  # 去全空行
    if not rows:
        return ""

    # 第一行作为表头
    header = rows[0]
    lines = ["| " + " | ".join(header) + " |"]
    lines.append("| " + " | ".join(["---"] * len(header)) + " |")
    for row in rows[1:]:
        # 补齐列数
        while len(row) < len(header):
            row.append("")
        lines.append("| " + " | ".join(row[: len(header)]) + " |")

    return "\n".join(lines)


def _read_text(filepath: str) -> str:
    """读取纯文本或 Markdown 文件（自动检测编码）"""
    # 依次尝试常见中文编码
    for enc in ["utf-8", "gbk", "gb2312", "gb18030", "latin-1"]:
        try:
            with open(filepath, "r", encoding=enc) as f:
                text = f.read()
            if text.strip():
                return text
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ValueError("文件中没有可读取的文本内容或编码不支持")
