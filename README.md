# WebMind

一个命令行下的 RAG 网页知识问答工具。输入网页链接，即可对其内容进行问答。

## 快速开始

1. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```

2. 配置 API Key：
   编辑 `.env` 文件，填入你的 DeepSeek API Key：
   ```
   DEEPSEEK_API_KEY=sk-你的Key
   ```

3. 加载网页：
   ```bash
   python main.py load https://example.com
   ```

4. 提问：
   ```bash
   python main.py ask "这个网页讲了什么？"
   ```

5. 交互模式：
   ```bash
   python main.py
   ```

## 命令

| 命令 | 说明 |
|------|------|
| `load <url>` | 加载网页到知识库 |
| `ask <问题>` | 基于当前知识库回答问题 |
| `status` | 查看知识库状态 |
| `reset` | 清空知识库 |

## 项目结构

```
├── main.py        # CLI 入口
├── crawler.py     # 网页爬取与正文提取
├── chunker.py     # 文本分块
├── retriever.py   # Embedding + 向量检索
├── llm.py         # DeepSeek API 调用
├── tests/         # 测试
└── chroma_db/     # 向量数据库（运行时生成）
```

## 技术栈

- Python 3.10+
- DeepSeek API（LLM + Embedding）
- ChromaDB（向量数据库）
- BeautifulSoup（网页解析）

## License

MIT
