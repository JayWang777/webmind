def _safe_overlap_tail(text: str, max_chars: int) -> str:
    """安全地从末尾取重叠内容——以句子边界截断，不切碎语义

    按优先级：句子结束符（。！？）> 段落结束（\n）> 字符截断
    """
    if len(text) <= max_chars:
        return text
    tail = text[-max_chars:]
    # 找到第一个句子边界
    for sep in ("。", "！", "？", "\n", ".", "!", "?"):
        idx = tail.find(sep)
        if idx != -1:
            return tail[idx + len(sep) :]
    return tail


def chunk(
    text: str,
    source_url: str,
    chunk_size: int = 500,
    overlap: int = 50,
) -> list[dict]:
    """将文本切分为块，每块附带元数据

    按段落(\n\n)切分，合并到目标块大小，保留重叠。
    返回 [{"text": str, "metadata": {"source": str, "chunk_id": int}}, ...]
    """
    if not text.strip():
        return []

    # 按段落分割
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks = []
    current_chunk = ""
    chunk_id = 0

    for para in paragraphs:
        if not current_chunk:
            current_chunk = para
        elif len(current_chunk) + len(para) < chunk_size:
            current_chunk += "\n\n" + para
        else:
            chunks.append(_make_chunk(current_chunk, source_url, chunk_id))
            chunk_id += 1
            # 重叠：保留上一块末尾的内容（以句子边界截断）
            if overlap > 0 and len(current_chunk) > overlap:
                tail = _safe_overlap_tail(current_chunk, overlap)
                current_chunk = tail + "\n\n" + para
            else:
                current_chunk = para

    if current_chunk:
        chunks.append(_make_chunk(current_chunk, source_url, chunk_id))

    return chunks


def _make_chunk(text: str, source: str, chunk_id: int) -> dict:
    return {
        "text": text,
        "metadata": {
            "source": source,
            "chunk_id": chunk_id,
        },
    }
