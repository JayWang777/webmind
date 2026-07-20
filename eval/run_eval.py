"""检索评测脚本 —— 支持四种检索模式对比

用法：
    python eval/run_eval.py                                  # 纯向量（默认，top_k=3）
    python eval/run_eval.py --mode bm25                      # BM25 检索
    python eval/run_eval.py --mode hybrid                    # 混合检索（向量+BM25+RRF）
    python eval/run_eval.py --mode full                      # 混合+Rerank（完整管线）
    python eval/run_eval.py --top_k 5                        # 指定 top_k
    python eval/run_eval.py --compare                        # 运行全部四种模式并输出对比
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from retriever import Retriever
from rag.bm25 import BM25Retriever
from rag.hybrid import HybridRetriever
from rag.rerank import rerank_hybrid


def normalize(s: str) -> str:
    """归一化：去所有空白 + 转小写，便于锚点子串匹配"""
    return "".join(s.split()).lower()


def hit_rank(docs: list[dict], answer_key: str) -> int:
    """返回命中排名（1 起），未命中返回 0"""
    key = normalize(answer_key)
    for rank, d in enumerate(docs, 1):
        if key in normalize(d["text"]):
            return rank
    return 0


def evaluate(mode: str, top_k: int = 3) -> tuple[float, float]:
    """运行评测，返回 (hit_at_k, mrr)"""
    dataset = json.loads(
        (Path(__file__).parent / "dataset.json").read_text(encoding="utf-8")
    )

    # 初始化检索器
    if mode == "bm25":
        searcher = lambda q, k: BM25Retriever().query(q, top_k=k)
    elif mode == "hybrid":
        hybrid = HybridRetriever()
        searcher = lambda q, k: hybrid.query(q, top_k=k)
    elif mode == "full":
        hybrid = HybridRetriever()

        def _searcher(q, k):
            candidates = hybrid.query(q, top_k=10)  # 取 top-10 然后 rerank
            return rerank_hybrid(candidates, q, top_k=k)

        searcher = _searcher
    else:  # vector
        r = Retriever()
        searcher = lambda q, k: r.query(q, top_k=k)

    hits = 0
    rr_sum = 0.0
    rows = []
    for item in dataset:
        docs = searcher(item["question"], top_k)
        rank = hit_rank(docs, item["answer_key"])
        hit = 1 <= rank <= top_k
        if hit:
            hits += 1
            rr_sum += 1.0 / rank
        rows.append((item["id"], hit, rank, item["question"][:34]))

    n = len(dataset)
    hit_ratio = hits / n
    mrr = rr_sum / n

    if not args.compare:
        print("=" * 60)
        print(f"检索评测  |  {n} 题  |  mode={mode}  |  top_k={top_k}")
        print("=" * 60)
        print(f"Hit@{top_k}:  {hits}/{n} = {hit_ratio:.3f}")
        print(f"MRR@{top_k}:  {mrr:.3f}")
        print("-" * 60)
        for id_, hit, rank, q in rows:
            mark = "✓" if hit else "✗"
            rank_s = f"rank={rank}" if hit else "未命中"
            print(f"  {mark} [{id_:2d}] {rank_s:8s} {q}")

    return hit_ratio, mrr


def run_compare(top_k: int = 3):
    """运行全部四种模式并输出对比"""
    modes = [
        ("纯向量", "vector"),
        ("纯 BM25", "bm25"),
        ("混合 (RRF)", "hybrid"),
        ("混合 + Rerank", "full"),
    ]

    results = []
    for label, mode in modes:
        hit, mrr = evaluate(mode, top_k)
        results.append((label, hit, mrr))
        print()  # 每模式间空一行

    print("=" * 60)
    print(f" 对比总结  |  {top_k=}")
    print("=" * 60)
    print(f"  {'模式':<18s} {'Hit@k':>8s} {'MRR@k':>8s}")
    print(f"  {'-' * 18} {'-' * 8} {'-' * 8}")
    for label, hit, mrr in results:
        print(f"  {label:<18s} {hit:>7.1%} {mrr:>7.1%}")

    # 计算提升
    vec_hit, vec_mrr = results[0][1], results[0][2]
    final_hit, final_mrr = results[-1][1], results[-1][2]
    if vec_hit > 0:
        print(
            f"\n  Hit@{top_k} 提升: {final_hit - vec_hit:+.1%} ({vec_hit:.0%} → {final_hit:.0%})"
        )
    if vec_mrr > 0:
        print(
            f"  MRR@{top_k} 提升: {final_mrr - vec_mrr:+.1%} ({vec_mrr:.0%} → {final_mrr:.0%})"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="WebMind 检索评测")
    parser.add_argument(
        "--mode",
        choices=["vector", "bm25", "hybrid", "full"],
        default="vector",
        help="检索模式",
    )
    parser.add_argument("--top_k", type=int, default=3, help="top_k")
    parser.add_argument("--compare", action="store_true", help="运行全部四种模式对比")
    args = parser.parse_args()

    if args.compare:
        run_compare(top_k=args.top_k)
    else:
        evaluate(mode=args.mode, top_k=args.top_k)
