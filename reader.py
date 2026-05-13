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
    """从 PDF 提取文本"""
    import pdfplumber

    parts = []
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                parts.append(text)

    if not parts:
        raise ValueError("PDF 文件中没有可提取的文本内容")
    return "\n\n".join(parts)


def _read_text(filepath: str) -> str:
    """读取纯文本或 Markdown 文件"""
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()
    if not text.strip():
        raise ValueError("文件中没有可读取的文本内容")
    return text
