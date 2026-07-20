"""将 knowledge_base 文档灌入 ChromaDB

用法：
    python scripts/ingest_kb.py                     # 灌入全部文档
    python scripts/ingest_kb.py --reset              # 先清空知识库再导入
"""

import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from retriever import Retriever
from chunker import chunk
from reader import read_file


def ingest_all(kb_dir: Path, reset: bool = False):
    retriever = Retriever()

    if reset:
        print("清空现有知识库...")
        retriever.reset()
        print("知识库已清空")

    md_files = sorted(kb_dir.rglob("*.md"))

    total_chunks = 0
    total_files = 0
    for fpath in md_files:
        # 跳过以 _ 开头的文件（索引等辅助文件）
        if fpath.name.startswith("_"):
            continue

        display_name = str(fpath.relative_to(kb_dir))
        try:
            text = read_file(str(fpath))
        except Exception as e:
            print(f"  [跳过] {display_name} — 读取失败: {e}")
            continue

        chunks_list = chunk(text, display_name, chunk_size=500, overlap=50)
        if not chunks_list:
            continue

        try:
            retriever.add_documents(chunks_list)
            total_chunks += len(chunks_list)
            total_files += 1
            if total_files % 20 == 0:
                print(f"  进度: {total_files} 个文件, {total_chunks} chunk...")
        except Exception as e:
            print(f"  [失败] {display_name} — 入库失败: {e}")

    print(f"\n入库完成！")
    print(f"  文件数: {total_files}")
    print(f"  chunk 总数: {total_chunks}")
    print(f"  知识库现共 {retriever.count()} 条")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="灌入知识库文档")
    parser.add_argument("--reset", action="store_true", help="清空后导入")
    args = parser.parse_args()

    kb_dir = Path(__file__).parent / "knowledge_base"
    if not kb_dir.exists():
        print(f"错误: 目录不存在 {kb_dir}。请先运行 python scripts/generate_kb.py")
        sys.exit(1)

    ingest_all(kb_dir, reset=args.reset)
