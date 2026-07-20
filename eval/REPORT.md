# WebMind 检索评测报告

## 结论

**混合检索 + Rerank 完整管线相比纯向量检索**：

| 指标 | 纯向量 | 混合 + Rerank | 提升 |
|------|-------|-------------|------|
| **Hit@3** | 88.6% | **97.1%** | **+8.6%** |
| **MRR@3** | 81.0% | **97.1%** | **+16.2%** |

## 评测集

- **总量**: 35 题
- **来源覆盖**: AI 行业研报 / 技术产品文档 / 技术博客 / 企业制度 / 新闻
- **难度类型**: 精确检索(14) + 语义匹配(10) + 混合(10) + 数字/位置(1)
- **指标**: Hit@k（召回成功率）+ MRR@k（排名敏感性），零成本可算

## 四种模式对比 (top-3)

| 模式 | Hit@3 | MRR@3 | 说明 |
|------|-------|-------|------|
| 纯向量 | 88.6% | 81.0% | 原始 baseline（仅 ChromaDB 余弦检索） |
| 纯 BM25 | 85.7% | 81.0% | 关键词精确匹配（rank_bm25） |
| 混合 (RRF) | 94.3% | 81.0% | 向量 + BM25 → RRF 融合 |
| **混合 + Rerank** | **97.1%** | **97.1%** | RRF → bge-reranker-base 交叉编码重排 |

## 剩余未命中的题

- **1 题** (id=6)：中国市场占比 —— 锚点"全球大模型市场规模"出现在多个文档中，top-3 竞争激烈

## 执行方法

```bash
# 纯向量
python eval/run_eval.py --mode vector
# BM25
python eval/run_eval.py --mode bm25
# 混合 (RRF)
python eval/run_eval.py --mode hybrid
# 完整管线 (混合+Rerank)
python eval/run_eval.py --mode full
# 四种模式一次对比
python eval/run_eval.py --compare
```
