"""文件解析模块 —— 支持 PDF、Markdown、纯文本"""
from pathlib import Path


def read_file(filepath: str) -> str:
    """读取文件内容。根据后缀自动选择解析方式。

    支持: .pdf / .txt / .md
    返回: 纯文本内容
    """
    path = Path(filepath)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return _read_pdf(filepath)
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
        lines.append("| " + " | ".join(row[:len(header)]) + " |")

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
