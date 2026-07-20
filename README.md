# WebMind

多来源文档 RAG 问答工具——加载网页或文件，用自然语言提问，AI 基于知识库回答。

## 效果

| 检索模式 | Hit@3 | MRR@3 |
|---------|-------|-------|
| 纯向量（bge-small-zh） | 88.6% | 81.0% |
| + BM25 + RRF 融合 | 94.3% | 81.0% |
| **+ bge-reranker-base 重排** | **97.1%** | **97.1%** |

35 题多源评测集，覆盖 4 种难度（精确/语义/混合/数值）。

## 功能

- **多来源加载**：网页链接、PDF、TXT、Markdown
- **双层检索管线**：向量检索 + BM25 关键词 → RRF 融合 → Cross-encoder 重排
- **流式回答**：SSE 实时输出，Markdown 后端渲染
- **多轮对话**：Session 隔离 + Query 改写（代词消解、省略补全）
- **Redis 缓存**：LLM 响应（1h TTL）+ 检索结果（5min TTL），重复问题秒回
- **对话历史**：会话级独立上下文（浏览器刷新不丢历史）
- **结构化日志**：request_id 全链路追踪，支持 JSON 格式（Docker 生产用）

## 快速开始

### 1. 安装

```bash
pip install -r requirements.txt
```

### 2. 配置

```bash
cp .env.example .env
```

编辑 `.env`，填入 DeepSeek API Key：

```
DEEPSEEK_API_KEY=sk-你的Key
```

### 3. 启动

```bash
python app.py
```

浏览器打开 `http://127.0.0.1:5000`

> 首次运行会自动下载 embedding 模型（~30MB）和 reranker 模型（~1GB），之后不再下载。

### 可选：Redis 缓存

装 Redis，启动后自动启用缓存降级（无 Redis 不影响运行）。

```bash
redis-server                    # 启动 Redis
python app.py                   # 缓存自动生效
```

## 使用说明

| 操作 | 方式 |
|------|------|
| 加载网页 | 左侧输入网址，点"加载到知识库" |
| 上传文件 | 左侧选择 PDF / TXT / MD 文件 |
| 提问 | 底部输入框打字发送 |
| 聚焦单篇 | 点击左侧某个来源，只在那一篇里搜索 |
| 删除来源 | 鼠标悬停，点 × |
| 清空知识库 | 顶部"清空知识库"按钮 |

## 项目结构

```
├── app.py              # FastAPI 后端（路由 + 缓存 + rewrite）
├── config.py           # pydantic-settings 统一配置
├── schemas.py          # Pydantic 请求校验模型
├── cache.py            # Redis 缓存层（LLM + 检索 + Session）
│
├── core/
│   └── logging.py      # 结构化日志 + request_id 链路追踪
│
├── rag/                # 检索管线
│   ├── bm25.py         # BM25 关键词检索（rank_bm25）
│   ├── hybrid.py       # RRF 融合引擎
│   └── rerank.py       # bge-reranker-base 交叉编码重排
│
├── eval/               # 评测系统
│   ├── dataset.json    # 35 题多源评测集
│   ├── run_eval.py     # 四种模式评测 + 对比
│   └── REPORT.md       # 基线对比报告
│
├── scripts/
│   ├── generate_kb.py  # 确定性知识库生成（seed=42）
│   └── ingest_kb.py    # 文档灌入库
│
├── crawler.py          # 网页爬取与正文提取
├── chunker.py          # 文本分块
├── retriever.py        # Embedding + ChromaDB 向量检索
├── llm.py              # DeepSeek API + Query 改写
├── reader.py           # PDF / TXT / MD 文件解析
│
├── main.py             # CLI 入口
├── static/             # Web 前端页面
├── tests/              # 测试
└── Dockerfile          # 容器化部署（可选）
```

## 技术栈

| 层 | 技术 |
|----|------|
| 框架 | **FastAPI** + Uvicorn（原 Flask 迁移） |
| 向量库 | ChromaDB + **BAAI/bge-small-zh-v1.5** |
| 关键词 | **BM25** (rank_bm25) + 中文二元分词 |
| 融合 | **RRF** (k=60) |
| 重排 | **BAAI/bge-reranker-base** (Cross-Encoder) |
| LLM | DeepSeek API（流式 / 一次性） |
| 缓存 | Redis（可选，无降级） |
| 日志 | 结构化日志 + request_id + JSON 格式 |
| 配置 | pydantic-settings + .env |
| 容器 | Docker / docker-compose |

## 评测

```bash
# 全部四种模式对比
python eval/run_eval.py --compare

# 指定模式和 top_k
python eval/run_eval.py --mode full --top_k 5
```

## License

MIT
