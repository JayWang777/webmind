# WebMind 项目代码教学文档

> 适合已掌握 Python 基础、想学习 AI 项目实战的读者。
> 本文档按项目实际搭建顺序，逐文件逐行讲解代码意图。

---

## 目录

1. [crawler.py — 网页爬取与正文提取](#1-crawlerpy--网页爬取与正文提取)
2. [chunker.py — 文本分块策略](#2-chunkerpy--文本分块策略)
3. [retriever.py — 向量数据库与 Embedding](#3-retrieverpy--向量数据库与-embedding)
4. [llm.py — LLM API 调用与流式响应](#4-llmpy--llm-api-调用与流式响应)
5. [reader.py — 多格式文件解析](#5-readerpy--多格式文件解析)
6. [main.py — CLI 命令行界面](#6-mainpy--cli-命令行界面)
7. [app.py — Flask Web 后端与 SSE 流式](#7-apppy--flask-web-后端与-sse-流式)
8. [static/index.html — 前端界面与交互逻辑](#8-staticindexhtml--前端界面与交互逻辑)

---

## 1. crawler.py — 网页爬取与正文提取

**项目阶段：Phase 1（数据获取层）**

这是 RAG 管线的第一步：给定一个 URL，把网页里的正文提取出来。

```python
import requests
from bs4 import BeautifulSoup
```
> 导入 HTTP 请求库和 HTML 解析库。`requests` 负责下载网页，`BeautifulSoup` 负责从 HTML 中提取我们需要的内容。

```python
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
}
```
> **关键技巧**：设置浏览器 User-Agent 头。很多网站会拒绝 Python 默认的 `Python-requests/x.x.x` 请求头，伪装成 Chrome 浏览器可以绕过基础反爬。

```python
def crawl(url: str) -> str:
    """下载网页并提取正文纯文本"""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        raise ValueError(f"无法访问网页: {url}（{e}）")
```
> 发送 HTTP GET 请求。`timeout=15` 防止被慢网站卡死（没有 timeout 可能挂几分钟）。
> `raise_for_status()` 检查 HTTP 状态码，4xx/5xx 会抛出异常。
> 捕获异常后重新包装为 `ValueError`，上层调用者只需捕捉这一种异常。

```python
    resp.encoding = resp.apparent_encoding
    soup = BeautifulSoup(resp.text, "html.parser")
```
> `apparent_encoding` 是 requests 从 HTTP 响应内容中自动检测的编码。中文网站常用 UTF-8 或 GBK，手动设置避免乱码。

```python
    for tag in soup(["script", "style", "nav", "footer", "noscript"]):
        tag.decompose()
```
> **去噪声**：移除不需要的 HTML 元素。`decompose()` 在 BeautifulSoup 中会彻底删除该节点及其子节点。

```python
    meta_text = _extract_meta(soup)
    main = _find_main_content(soup, url)
    content_text = _extract_text(main)
    if len(content_text) < 300:
        p_text = _extract_from_p_tags(soup)
        if len(p_text) > len(content_text):
            content_text = p_text
```
> **关键设计**：两层内容提取策略：
> 1. 先用 `_find_main_content` 找文章主体容器（通过类名、ID 匹配）
> 2. 如果提取内容太少（< 300 字符），用 `_extract_from_p_tags` 兜底——收集所有段落标签
>
> 这种"先精确后兜底"的模式在处理格式不一的网页时非常实用。

```python
    if not content_text.strip():
        raise ValueError("该网页没有可提取的正文内容")
```
> 空内容保护。如果网页是空白或纯 JS 渲染（例如 Vue/React 做的页面），requests 拿到的 HTML 没有正文，提前报错比后续出奇怪错误好。

```python
def _extract_text(element) -> str:
    raw_text = element.get_text(separator="\n", strip=True)
    lines = raw_text.split("\n")
    clean_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            if clean_lines and clean_lines[-1] != "":
                clean_lines.append("")
            continue
        if _is_noise(line):
            continue
        clean_lines.append(line)
    return "\n".join(clean_lines)
```
> 文本整理：合并多余空行、过滤噪声行。其中保留一个空行的逻辑比较巧妙——连续空行只保留一个，保持段落间距。

```python
def _find_main_content(soup, url: str = ""):
    candidates = []
    for tag in soup.find_all("article"):
        candidates.append(tag)
```
> 目标：找到网页的"正文区"。不同网站的结构不同，这里采用**多级匹配**策略。

```python
    content_selectors = [
        {"id": "artibody"},
        {"class_": "article-body"},
        {"id": "sohu_content"},
        # ... 更多新闻网站的 CSS 类名 ...
    ]
    for sel in content_selectors:
        for tag in soup.find_all(attrs=sel):
            text_len = len(tag.get_text(strip=True))
            if text_len > 200:
                candidates.append(tag)
```
> 遍历各种常见文章容器的类名/ID。找到多个候选后，返回**文本最长的那个**——文章正文通常比页脚、侧边栏长。

```python
def _is_noise(line: str) -> bool:
    if len(line) < 4:
        return True
    noise_keywords = [
        "Copyright", "版权", "All Rights",
        "分享到", "收藏", "点赞",
        "var ", "function(", "window.",
    ]
    for kw in noise_keywords:
        if kw in line:
            return True
    letters = sum(1 for c in line if c.isalpha() or ord(c) > 127)
    if letters < 2:
        return True
    return False
```
> 噪声过滤的**多层防线**：
> 1. 太短的行（< 4 字符）
> 2. 包含"分享到"、"Copyright" 等关键词的行
> 3. 实际字母/汉字少于 2 个的行（如纯标点符号）
> 4. 行首是 JavaScript 代码片段

**模式总结**：crawler.py 体现了"防御式编程"思想——多层兜底、容错优先，因为网络内容是不确定的。

**上手示例**：
```python
# 想自己试一试？
from crawler import crawl
text = crawl("https://example.com/article")
print(text[:500])  # 只看前 500 字符
```

---

## 2. chunker.py — 文本分块策略

**项目阶段：Phase 2（数据处理层）**

把长的正文切成短片段，这是 RAG（检索增强生成）的关键步骤——LLM 有上下文窗口限制，不能一次输入整本书。

```python
def chunk(
    text: str,
    source_url: str,
    chunk_size: int = 500,
    overlap: int = 50,
) -> list[dict]:
```
> 默认 `chunk_size=500`（半千字左右），`overlap=50`（保留重叠）。
>
> **为什么需要重叠**：如果一句话刚好在切分点断裂，下一块的开头会丢失前半句话的语境。重叠部分让上下文连贯。

```python
    if not text.strip():
        return []
```
> 空文本保护。

```python
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
```
> 按双换行（段落）分割。段落是最自然的语义单元，比按字符硬切好得多。

```python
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
            if overlap > 0 and len(current_chunk) > overlap:
                current_chunk = current_chunk[-overlap:] + "\n\n" + para
            else:
                current_chunk = para
```
> **分块算法**：逐段累积，累积到接近 `chunk_size` 时截断并保存为新块。然后从上一块末尾截取 `overlap` 字符作为下一块的开始（搭桥）。

```python
    if current_chunk:
        chunks.append(_make_chunk(current_chunk, source_url, chunk_id))

    return chunks
```
> 不要忘记最后一块。

```python
def _make_chunk(text: str, source: str, chunk_id: int) -> dict:
    return {
        "text": text,
        "metadata": {
            "source": source,
            "chunk_id": chunk_id,
        },
    }
```
> 每个块附带元数据（来源 URL、块编号），后续检索时可以追溯到原文。

**模式总结**：段落感知分割比固定字符切割更尊重文本结构。overlap 机制是 RAG 中的经典设计。

**上手示例**：
```python
text = "第一段内容。\n\n第二段内容。\n\n第三段内容。"
chunks = chunk(text, "https://example.com", chunk_size=20, overlap=5)
for c in chunks:
    print(f"  [{c['metadata']['chunk_id']}] {c['text'][:30]}...")
```

---

## 3. retriever.py — 向量数据库与 Embedding

**项目阶段：Phase 2~3（数据处理 + 检索层）**

这是 RAG 管线的核心：将文本转为向量存入数据库，提问时把问题也转成向量，在库中找最相似的文本片段。

```python
import os
import chromadb

os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

from sentence_transformers import SentenceTransformer
```
> `chromadb` 是轻量级向量数据库，无需单独部署（纯 Python）。
> `sentence-transformers` 提供本地 Embedding 模型。
>
> 设置 `HF_ENDPOINT` 为国内镜像，因为 huggingface.co 在国内被屏蔽。

```python
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")
EMBEDDER = None  # 延迟加载模型
```
> 数据库文件存在项目目录下的 `chroma_db/` 中。
> `EMBEDDER` 初始为 `None`，用到时才加载（**懒加载模式 Lazy Loading**），避免启动时等待。

```python
def _get_embedder():
    global EMBEDDER
    if EMBEDDER is None:
        print("正在下载 embedding 模型（BAAI/bge-small-zh-v1.5，约 30MB）...")
        EMBEDDER = SentenceTransformer("BAAI/bge-small-zh-v1.5")
        print("模型加载完成！")
    return EMBEDDER
```
> **单例模式**：模型只在第一次调用时下载加载，之后复用同一个实例。
>
> `bge-small-zh-v1.5` 是 BAAI（北京智源研究院）的中文 Embedding 小模型，30MB 左右。
> 将文本转成 512 维向量。"small" 意味着速度快、资源占用低，适合本地运行。

```python
class Retriever:
    def __init__(self, collection_name: str = "webmind"):
        self.client = chromadb.PersistentClient(path=CHROMA_DIR)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
```
> `PersistentClient` 数据自动保存到硬盘，程序重启不丢失。
> `hnsw:space: "cosine"` 使用**余弦相似度**衡量向量之间的相似程度。
>
> | 距离算法 | 适用场景 |
> |---------|---------|
> | cosine | 文本语义搜索（最常用） |
> | l2 | 数值特征匹配 |
> | ip | 内积，某些推荐场景 |

```python
    def _embed(self, texts: list[str]) -> list[list[float]]:
        model = _get_embedder()
        embeddings = model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()
```
> `normalize_embeddings=True` 将向量归一化为单位长度，配合 cosine 相似度使用。

```python
    def add_documents(self, chunks: list[dict]):
        texts = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        import time
        ids = [f"{m['source']}_{m['chunk_id']}_{time.time_ns()}" for m in metadatas]

        embeddings = self._embed(texts)
        self.collection.add(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )
```
> **注意**：我们手动计算了 embedding 再传给 ChromaDB，而不是让它自动处理。
> 好处是控制权在自己手里（可以用不同模型、分批处理等）。
>
> ID 用 `source + chunk_id + 时间戳` 确保唯一。

```python
    def query(self, question: str, top_k: int = 3, source: str | None = None) -> list[dict]:
        embedding = self._embed([question])[0]
        kwargs = {"query_embeddings": [embedding], "n_results": top_k}
        if source:
            kwargs["where"] = {"source": source}
        results = self.collection.query(**kwargs)
```
> **核心检索逻辑**：
> 1. 把用户的问题转为向量
> 2. 在库中找 top_k 个最相似的文本片段
> 3. 可选 `source` 过滤（"聚焦模式"）

```python
    def remove_source(self, source: str):
        self.collection.delete(where={"source": source})
```
> 通过元数据中的 source 字段删除指定网站的所有文档。

```python
    def reset(self):
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.get_or_create_collection(...)
```
> 清空知识库。先删集合再重建，比逐条删除快得多。

```python
    def get_sources(self) -> list[str]:
        results = self.collection.get()
        sources = set()
        for m in results.get("metadatas", []):
            if m and "source" in m:
                sources.add(m["source"])
        return sorted(sources)
```
> 用集合去重，返回所有已加载的来源。

**模式总结**：这是一个经典的向量数据库包装器（Wrapper），封装了 CRUD 操作。`_embed` 作为内部方法隔离了 embedding 实现细节，上层（main.py / app.py）只调用 `add_documents` / `query`，不需要知道向量是怎么算的。

**上手示例**：
```python
retriever = Retriever()
retriever.add_documents([
    {"text": "Python 是一种编程语言", "metadata": {"source": "wiki", "chunk_id": 0}},
    {"text": "Java 也是一种编程语言", "metadata": {"source": "wiki", "chunk_id": 1}},
])
results = retriever.query("Python 是什么")
for r in results:
    print(r["text"])
```

---

## 4. llm.py — LLM API 调用与流式响应

**项目阶段：Phase 3（推理层）**

将检索到的相关文档片段 + 用户问题发给 DeepSeek API，让 AI 基于文档回答问题。

```python
import requests
from dotenv import load_dotenv

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
```
> 通过 `.env` 文件加载 API Key 和配置。`.env` 不提交到 Git，防止密钥泄露。
> 提供默认值使得不配 `DEEPSEEK_BASE_URL` 时自动使用官方地址。
>
> `deepseek-chat` 是 DeepSeek V4 的模型名（旧版叫 deepseek-call）。

```python
def _build_messages(question: str, context: list[str], history=None) -> list[dict]:
    context_text = "\n\n---\n\n".join(context) if context else "无相关内容"

    messages = [
        {
            "role": "system",
            "content": (
                "你是 WebMind，一个专业的文档分析助手。\n\n"
                "【强制格式规范】\n"
                "你的每次回答必须使用 Markdown 结构化输出……\n"
                "1. **分段标题**：用 ## 或 ### 将回答分为多个小节\n"
                "2. **粗体强调**：关键结论用 **粗体** 标出\n"
                "3. **列表或表格**：多条信息用列表呈现\n"
                # ……（完整 system prompt）
            ),
        },
    ]
```
> **Prompt 工程的关键**：这是整个 AI 交互最重要的部分。
>
> `system` 角色设定 AI 的身份和行为规范。这里我们：
> - 告诉它身份（"WebMind，专业的文档分析助手"）
> - 强制 Markdown 格式输出
> - 规定回答结构（先摘录事实，再分析，最后总结）
> - 要求不确定时说不确定（"资料中未找到相关信息"）
>
> 好的 system prompt 让 AI 输出稳定、格式规范。

```python
    messages.append({"role": "user", "content": f"以下是需要参考的文档内容：\n\n{context_text}"})
    messages.append({"role": "assistant", "content": "好的，我已经阅读了文档内容，请提问。"})
```
> **预填充技巧**：先假装 AI 已读文档。这有两个作用：
> 1. 让 AI 知道"下面这些是参考材料"
> 2. 让 AI 确认已读完，下一轮才会真正分析

```python
    if history:
        for q, a in history[-5:]:
            messages.append({"role": "user", "content": q})
            messages.append({"role": "assistant", "content": a})
```
> 加上最近 5 轮对话历史，让 AI 理解上下文。太长会吃掉 token 配额。

```python
    messages.append({"role": "user", "content": question})
    return messages
```
> 最后追加用户当前问题。

```python
def ask_llm(question: str, context: list[str], history=None) -> str:
    if not DEEPSEEK_API_KEY:
        raise ValueError("请在 .env 文件中配置 DEEPSEEK_API_KEY")
```
> 防御检查：没配 Key 时报明确的错误信息，比等 API 返回 401 友好得多。

```python
    resp = requests.post(
        f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "messages": messages,
            "temperature": 0.3,    # ← 低温度，回答更确定
            "max_tokens": 4096,    # ← 最大输出长度
            "stream": False,
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]
```
> **关键参数**：
> - `temperature: 0.3`: 低温度使回答更确定、更"照搬原文"，适合问答场景。如果想让 AI 更创意（写故事等），调到 0.7~0.9。
> - `max_tokens: 4096`: 回答最大长度，差不多 3000 汉字。
> - `stream: False`: 非流式，等全部内容返回。
>
> 响应格式：`resp.json()["choices"][0]["message"]["content"]` 是 OpenAI 兼容 API 的标准结构。

```python
def ask_llm_stream(question: str, context: list[str], history=None):
    if not DEEPSEEK_API_KEY:
        raise ValueError("请在 .env 文件中配置 DEEPSEEK_API_KEY")

    messages = _build_messages(question, context, history)

    resp = requests.post(
        f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
        headers={...},
        json={
            "model": MODEL,
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": 4096,
            "stream": True,      # ← 关键区别：开启流式
        },
        timeout=120,             # ← 流式超时更长（120 秒）
        stream=True,
    )
    resp.raise_for_status()
```
> 流式模式的区别：
> - `stream: True` 让 API 逐字返回（类似打字机效果）
> - `timeout=120` 因为流式可能持续更久
> - 返回值从字符串变成了生成器（yield）

```python
    for line in resp.iter_lines():
        if not line:
            continue
        line = line.decode("utf-8")
        if line.startswith("data: "):
            data_str = line[6:]
            if data_str.strip() == "[DONE]":
                break
            try:
                chunk = json.loads(data_str)
                delta = chunk.get("choices", [{}])[0].get("delta", {})
                content = delta.get("content", "")
                if content:
                    yield content
            except json.JSONDecodeError:
                continue
```
> **SSE（Server-Sent Events）解析**：
> 每行以 `data: ` 开头，后面是 JSON 数据。
> `[DONE]` 是结束标记。
> `delta.content` 就是本次返回的文字片段。
>
> `yield` 让这个函数成为**生成器（Generator）**，每拿到一小块就吐出去，不等待全部完成。

**模式总结**：这是 AI 项目的标准 API 调用模式——system prompt + 文档上下文 + 历史对话 + 用户问题。流式/非流式两种模式可以在前端决定用哪种。

**上手示例**：
```python
# 非流式
answer = ask_llm("文章说了什么？", ["文章讨论了AI技术的发展..."])
print(answer)

# 流式
for chunk in ask_llm_stream("文章说了什么？", ["文章讨论了AI技术的发展..."]):
    print(chunk, end="", flush=True)
```

---

## 5. reader.py — 多格式文件解析

**项目阶段：Phase 1（数据获取层）**

支持用户上传 PDF、TXT、Markdown 文件，把它们变成纯文本进入 RAG 管线。

```python
from pathlib import Path

def read_file(filepath: str) -> str:
    path = Path(filepath)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return _read_pdf(filepath)
    elif suffix in (".txt", ".md", ".markdown"):
        return _read_text(filepath)
    else:
        raise ValueError(f"不支持的文件格式: {suffix}")
```
> 用 `pathlib.Path.suffix` 判断文件后缀，路由到不同的解析函数。
> 这是**策略模式**的简单实现——根据后缀选择处理方式。

```python
def _read_pdf(filepath: str) -> str:
    import pdfplumber

    parts = []
    with pdfplumber.open(filepath) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            page_parts = []

            text = page.extract_text()
            if text:
                page_parts.append(text)

            tables = page.extract_tables()
            if tables:
                for table in tables:
                    if table and len(table) > 0:
                        md = _table_to_markdown(table)
                        if md:
                            page_parts.append(md)

            if page_parts:
                parts.append(f"第{i}页\n\n" + "\n\n".join(page_parts))
```
> **PDF 解析的难点**：PDF 不是"文本文件"，而是排版文件。
> - `extract_text()` 提取段落文本
> - `extract_tables()` 提取表格
> - 每页标注 "第 X 页"，后续引用时能知道信息在哪一页

```python
def _table_to_markdown(table: list[list[str | None]]) -> str:
    if not table:
        return ""
    rows = [[str(c) if c is not None else "" for c in row] for row in table]
    rows = [r for r in rows if any(c.strip() for c in r)]
```
> 表格转 Markdown：清理 None，去全空行。

```python
    header = rows[0]
    lines = ["| " + " | ".join(header) + " |"]
    lines.append("| " + " | ".join(["---"] * len(header)) + " |")
    for row in rows[1:]:
        while len(row) < len(header):
            row.append("")
        lines.append("| " + " | ".join(row[:len(header)]) + " |")

    return "\n".join(lines)
```
> Markdown 表格格式：第一行表头，第二行对齐标记 `|---|`, 之后是数据行。
> 每行用 `|` 分隔列，`---` 表示该列对齐方式。

```python
def _read_text(filepath: str) -> str:
    for enc in ["utf-8", "gbk", "gb2312", "gb18030", "latin-1"]:
        try:
            with open(filepath, "r", encoding=enc) as f:
                text = f.read()
            if text.strip():
                return text
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ValueError("文件中没有可读取的文本内容或编码不支持")
```
> **多编码探测**：UTF-8 是首选，但国内很多文本文件是 GBK 编码的。
> 按顺序尝试常见的中文编码，直到能成功读取为止。
> `latin-1` 作为最后的"万能编码"兜底（任何字节都能解码，但结果可能乱码）。

**模式总结**：适配器模式——把不同格式统一转为纯文本，后续管线不需要关心原始格式。

**上手示例**：
```python
text = read_file("report.pdf")
print(text[:500])
```

---

## 6. main.py — CLI 命令行界面

**项目阶段：Phase 4（交互层）**

命令行模式：加载网页、提问、查看状态。

```python
import argparse
from crawler import crawl
from chunker import chunk
from retriever import Retriever
from llm import ask_llm
```
> 导入其他模块。CLI 是整合者，把所有组件串起来。

```python
def cmd_load(url: str):
    print(f"正在加载: {url}")
    try:
        text = crawl(url)
        print(f"已提取 {len(text)} 字符")
    except ValueError as e:
        print(f"错误: {e}")
        return
```
> `ValueError` 是 crawler 定义的统一异常类型，这里只捕获它。

```python
    chunks = chunk(text, url)
    print(f"已切分为 {len(chunks)} 个片段")

    retriever = Retriever()
    try:
        retriever.add_documents(chunks)
        print(f"已存入知识库，可以开始提问了！")
    except Exception as e:
        print(f"存入知识库失败: {e}")
```
> RAG 管线走完：crawl → chunk → retriever。
> CRUD 中的 C（Create）已完成。

```python
def cmd_ask(question: str):
    retriever = Retriever()
    if retriever.is_empty:
        print("知识库为空，请先用 load 命令加载网页")
        return
```
> 防御检查：知识库为空时提醒用户。

```python
    docs = retriever.query(question)
    texts = [d["text"] for d in docs]
    print(f"找到 {len(texts)} 个相关片段")

    print("正在思考...")
    try:
        answer = ask_llm(question, texts)
        print(f"\n回答:\n{answer}")
    except ValueError as e:
        print(f"错误: {e}")
    except Exception as e:
        print(f"API 请求失败: {e}")
```
> 检索 → 生成。RAG 的 G（Generate）完成。

```python
def main():
    parser = argparse.ArgumentParser(description="WebMind - 网页知识问答工具")
    parser.add_argument("command", nargs="?", help="命令: load / ask / status / reset")
    parser.add_argument("arg", nargs="?", help="命令参数")

    args = parser.parse_args()

    if not args.command:
        interactive_mode()
        return
```
> `nargs="?"` 表示参数可选。没有命令时进入交互模式。

```python
    if args.command == "load":
        if not args.arg:
            print("用法: python main.py load <url>")
            return
        cmd_load(args.arg)
    elif args.command == "ask":
        ...
    elif args.command == "status":
        cmd_status()
    elif args.command == "reset":
        cmd_reset()
    else:
        print(f"未知命令: {args.command}")
```
> 命令路由。argparse 让命令行解析非常简单。

```python
if __name__ == "__main__":
    try:
        main()
    except KeyError as e:
        if "_type" in str(e):
            print("错误: ChromaDB 与当前 Python 版本不兼容。")
            print("解决方法: 删除 chroma_db 目录后重试：")
            print("  rd /s chroma_db")
        else:
            print(f"程序内部错误: {e}")
    except Exception as e:
        print(f"程序出错: {e}")
```
> 顶层异常捕获：根据错误特征给出友好提示。
> 这里捕获了 ChromaDB 版本不兼容的常见问题，让用户知道怎么解决。

**模式总结**：CLI 是 MVC 模式中的 Controller，控制数据流向。交互模式直接替代 Flask 前端作为对话入口。

**上手示例**：
```bash
python main.py load https://example.com
python main.py ask "文章讲了什么"
python main.py status
python main.py reset
```

---

## 7. app.py — Flask Web 后端与 SSE 流式

**项目阶段：Phase 4（交互层——Web 界面）**

Flask 提供 RESTful API 和 SSE 流式接口，让浏览器可以与 RAG 管线交互。

```python
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
```
> 确保 Flask 能找到同目录的 Python 模块（crawler、chunker 等）。
> 虽然简单但很关键——不这么设置会报 `ModuleNotFoundError`。

```python
from flask import Flask, request, jsonify, send_from_directory, Response, stream_with_context
from crawler import crawl
from chunker import chunk
from retriever import Retriever
from llm import ask_llm, ask_llm_stream
from reader import read_file
```
> 导入所有组件。app.py 是 Web 版本的 main.py。

```python
app = Flask(__name__, static_folder="static", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 上传最大 16MB
```
> `static_folder="static"` 指定前端文件目录。
> `MAX_CONTENT_LENGTH` 保护：限制上传 16MB，防止恶意大文件攻击。

```python
UPLOAD_DIR = Path(__file__).parent / "uploads"
_history: list[tuple[str, str]] = []
TITLES_FILE = Path(__file__).parent / "titles.json"
```
> 上传文件存到 `uploads/` 目录。
> 对话历史存在内存（重启丢失）。
> 网页标题存到 `titles.json`（持久化，因为重爬浪费资源）。

```python
def _load_titles() -> dict[str, str]:
    try:
        with open(TITLES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
```
> 文件读写加 `try-except`：第一次运行时文件不存在，返回空字典即可。

```python
def _extract_title_from_text(text: str) -> str:
    first_line = text.split("\n")[0].strip() if text else ""
    if first_line.startswith("标题："):
        return first_line[3:].strip()
    return ""
```
> 从爬取文本的第一行提取标题（crawler 已经处理好了格式）。

```python
@app.route("/api/load", methods=["POST"])
def api_load():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "请输入网址"}), 400
```
> `silent=True` 让 `get_json()` 在解析失败时返回 None 而不是报错。
> 400 是 HTTP 状态码，表示"客户端错误"。

```python
    try:
        text = crawl(url)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
```
> 统一返回 `jsonify`，前端统一处理 JSON 格式。

```python
    retriever = Retriever()
    try:
        retriever.add_documents(chunks)
    except Exception as e:
        return jsonify({"error": f"存入知识库失败: {e}"}), 500
```
> 500 是"服务器内部错误"。区分 400 和 500 让前端可以做不同处理。

```python
    title = _extract_title_from_text(text)
    if title:
        _titles[url] = title
        _save_titles(_titles)
    return jsonify({"ok": True, "title": title or "", "url": url, "chars": len(text), "chunks": len(chunks)})
```
> 成功返回数据，包括提取的字符数和分块数。

```python
@app.route("/api/upload", methods=["POST"])
def api_upload():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "请选择文件"}), 400
```
> 文件上传处理。

```python
    display_name = file.filename
    suffix = Path(display_name).suffix
    import uuid
    safe_name = uuid.uuid4().hex + suffix
    UPLOAD_DIR.mkdir(exist_ok=True)
    filepath = UPLOAD_DIR / safe_name
    file.save(str(filepath))
```
> **处理中文文件名**：`werkzeug.secure_filename()` 会删掉中文字符。
> 这里用 UUID 生成安全文件名，原始文件名只用于显示。

```python
    try:
        text = read_file(str(filepath))
    except ValueError as e:
        filepath.unlink(missing_ok=True)
        return jsonify({"error": str(e)}), 400
```
> `filepath.unlink(missing_ok=True)`：解析失败时清理临时文件。

```python
    filepath.unlink(missing_ok=True)  # 用完即删
```
> 上传的文件解析完成后立即删除，不保留在服务器上。

```python
@app.route("/api/ask/stream", methods=["POST"])
def api_ask_stream():
    """流式提问——SSE 实时返回"""
```
> SSE 端点，返回 `text/event-stream` 格式的流式响应。

```python
    def generate():
        full_parts = []
        try:
            for chunk in ask_llm_stream(question, texts, _history):
                full_parts.append(chunk)
                yield f"data: {chunk}\n\n"
        except Exception as e:
            yield f"data: [ERROR]{e}\n\n"
```
> 生成器函数：收到 AI 的逐块输出，立即 `yield` 给前端（SSE 格式）。

```python
        full_text = "".join(full_parts)
        if docs:
            refs = []
            for d in docs:
                src = d.get("source", "") or ""
                cid = d.get("chunk_id", 0)
                refs.append(f"{src}（第{cid + 1}段）")
            full_text += "\n\n---\n📎 参考来源：" + " · ".join(refs)
```
> 回答后面附加参考来源，让用户知道信息来自哪里。这是 RAG 的重要特点——可溯源。

```python
        try:
            import markdown
            rendered = markdown.markdown(full_text, extensions=["tables", "fenced_code"])
            encoded = base64.b64encode(rendered.encode("utf-8")).decode("ascii")
            yield f"data: [RENDERED]{encoded}\n\n"
```
> **关键技巧**：在后端用 Python `markdown` 库把 AI 输出的 Markdown 渲染成 HTML。
> 然后用 Base64 编码（解决 HTML 中的换行会切断 SSE 行解析的问题）。
> 前端收到 `[RENDERED]` 标记就直接解码展示，不用在前端渲染 Markdown。

```python
    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
```
> `stream_with_context` 保持 Flask 的请求上下文在生成器函数中可用。
> `X-Accel-Buffering: no` 告诉 Nginx（如果有）不要缓冲这个响应。

```python
@app.route("/api/status", methods=["GET"])
def api_status():
    retriever = Retriever()
    sources = retriever.get_sources()
    return jsonify({
        "count": retriever.count(),
        "sources": [{"url": s, "title": _titles.get(s, "")} for s in sources],
        "is_empty": retriever.is_empty,
    })
```
> 状态查询接口，返回知识库的文档数和来源列表。

```python
@app.route("/api/delete", methods=["POST"])
def api_delete():
    data = request.get_json(silent=True) or {}
    source = (data.get("source") or "").strip()
    if not source:
        return jsonify({"error": "请指定要删除的网页"}), 400
    retriever = Retriever()
    retriever.remove_source(source)
    _titles.pop(source, None)
    _save_titles(_titles)
    return jsonify({"ok": True})
```
> 删除单个来源及其标题。

```python
@app.route("/api/reset", methods=["POST"])
def api_reset():
    global _history, _titles
    retriever = Retriever()
    retriever.reset()
    _history = []
    _titles = {}
    _save_titles(_titles)
    return jsonify({"ok": True})
```
> 清空所有。

```python
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
```
> `host="127.0.0.1"` 只允许本机访问。
> `debug=True` 开发模式下修改代码后自动重启（生产环境要关掉）。

**模式总结**：Flask RESTful API + SSE 流式。后端渲染 Markdown + Base64 编码解决 SSE 换行问题是这个项目的一个巧妙的工程优化。

---

## 8. static/index.html — 前端界面与交互逻辑

**项目阶段：Phase 4（交互层——前端）**

单页 HTML，包含 CSS 样式和 JavaScript 逻辑。没有用框架，纯手写。

```html
<style>
  :root {
    --bg: #0f1729;
    --panel: #1e293b;
    --border: #334155;
    --primary: #3b82f6;
    --text: #f1f5f9;
    --text2: #94a3b8;
    --green: #22c55e;
    --red: #ef4444;
    --radius: 10px;
  }
</style>
```
> CSS 变量定义颜色主题——深色风格，适合长时间阅读的使用场景。

```html
<aside class="sidebar">
  <!-- 左侧栏：加载网页、上传文件、来源列表 -->
</aside>
<main class="main">
  <!-- 右侧对话区 -->
</main>
```
> 两栏布局：左侧操作面板 + 右侧对话区。

```javascript
async function loadUrl() {
  const url = input.value.trim();
  if (!url) { toast('请输入网址'); return; }

  btn.disabled = true;
  btn.textContent = '加载中...';
  try {
    const resp = await fetch('/api/load', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({url}),
    });
    const data = await resp.json();
    if (data.error) { toast('error', data.error); return; }
    toast(`已加载！提取了 ${data.chars} 字符`);
    refreshStatus();
  } catch (e) {
    toast('error', '请求失败: ' + (e.message || '请检查后端'));
  } finally {
    btn.disabled = false;
    btn.textContent = '加载到知识库';
  }
}
```
> **UI 状态的正确处理**：
> 1. **请求前**：禁用按钮，文字变"加载中..."
> 2. **请求中**：按钮不可点击，防止重复提交
> 3. **结束时（finally）**：无论成功还是失败，恢复按钮状态
>
> `catch` 块捕获网络错误（如后端没启动），显示友好提示。

```javascript
async function askQuestion(event) {
  event.preventDefault();
  // ...

  addMessage('user', question);
  input.value = '';
  btn.disabled = true;

  const typingId = addTyping();
```
> 先渲染用户消息，再清空输入框，然后显示"打字中"动画。

```javascript
  const reader = resp.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    const chunk = decoder.decode(value, { stream: true });
    const lines = chunk.split('\n');
    for (const line of lines) {
      if (!line.startsWith('data: ')) continue;
      const data = line.slice(6);
```
> **Stream API 逐行读取 SSE 响应**：
> - `getReader()` 获取流读取器
> - `await reader.read()` 异步读取每个数据块
> - 每次读到一行 `data: ...`，去掉前缀后执行

```javascript
      if (data.startsWith('[RENDERED]')) {
        const b64 = data.slice(10);
        const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
        fullTextRendered = new TextDecoder('utf-8').decode(bytes);
        continue;
      }
```
> Base64 解码后端渲染好的 HTML。`atob` 将 Base64 转二进制，`TextDecoder` 再转 UTF-8。

```javascript
      fullText += data;
      if (!aiDiv) {
        removeTyping(typingId);
        aiDiv = addMessageRaw('ai', '');
      }
      aiDiv.querySelector('.msg-body').textContent = fullText;
```
> **流式显示**：持续更新消息气泡的内容，形成"打字机"效果。

```javascript
      const bodyEl = aiDiv.querySelector('.msg-body');
      bodyEl.classList.remove('streaming');
      if (typeof fullTextRendered !== 'undefined' && fullTextRendered) {
        bodyEl.innerHTML = fullTextRendered;
      } else {
        bodyEl.textContent = fullText;
      }
```
> **流式结束后的关键切换**：
> - 流式过程中用 `textContent` 显示纯文本（快、无闪烁）
> - 流式结束后切换到后端渲染好的 HTML（美观、带格式）
> - 这种"先纯文本后 HTML"的策略解决了 Markdown 渲染延迟的问题

```javascript
function saveHistory() {
  const msgs = [];
  document.querySelectorAll('#chatMessages .message').forEach(el => {
    const clone = el.cloneNode(true);
    clone.querySelector('.msg-del')?.remove();
    clone.querySelector('.time')?.remove();
    const body = clone.querySelector('.msg-body');
    if (body) {
      if (el.classList.contains('user')) msgs.push({role:'user', text: body.textContent.trim()});
      if (el.classList.contains('ai')) msgs.push({role:'ai', text: body.innerHTML.trim()});
    }
  });
  localStorage.setItem('webmind_history', JSON.stringify(msgs.slice(-50)));
}
```
> **localStorage 持久化对话历史**：
> - 保存前清理掉删除按钮和时间戳元素
> - 用户消息存纯文本，AI 消息存 HTML
> - 只保留最近 50 条

```javascript
function loadHistory() {
  try {
    const data = JSON.parse(localStorage.getItem('webmind_history') || '[]');
    if (data.length === 0) return;
    // 恢复消息到界面
  } catch(e) {}
}
```
> 刷新页面后恢复历史对话。

```javascript
const _addMessage = addMessage;
addMessage = function(role, text) {
  _addMessage(role, text);
  saveHistory();
};
```
> **Monkey Patch**：覆盖原始 `addMessage` 函数，在每次添加消息后自动保存历史。

**模式总结**：前端采用"原生 JS + Fetch API + 流式读取"的架构，没有使用 React/Vue 等框架，适合小型工具类项目。localStorage 持久化、UI 状态管理（禁用按钮、打字动画）是前端交互的基本功。

---

## 附录：完整 RAG 管线图

```
用户输入 URL
    │
    ▼
┌─────────────┐
│  crawler.py │  ← 下载网页，提取正文
└──────┬──────┘
       │ 纯文本
       ▼
┌─────────────┐
│  chunker.py │  ← 按段落切分，加 overlap
└──────┬──────┘
       │ 多个文本片段
       ▼
┌───────────────┐
│  retriever.py │  ← 转成向量，存入 ChromaDB
│  (Embedding)  │
└──────┬───────-┘
       │
       │ 用户提问
       ▼
┌───────────────┐
│  retriever.py │  ← 问题转向量 → 检索最近似片段
│  (query)      │
└──────┬───────-┘
       │ 相关文档片段
       ▼
┌─────────────┐
│   llm.py    │  ← 组装 prompt → 调 DeepSeek API
│   (ask)     │
└──────┬──────┘
       │ AI 回答（Markdown）
       ▼
┌─────────────┐
│  app.py     │  ← SSE 流式返回 → 前端展示
│  / 前端     │
└─────────────┘
```

**各文件的调用关系**：

```
main.py（CLI 入口）
  ├── crawler.py  → 下载网页
  ├── chunker.py  → 切分文本
  ├── retriever.py → 向量存储与检索
  └── llm.py      → AI 问答

app.py（Web 入口）
  ├── crawler.py  → 下载网页
  ├── chunker.py  → 切分文本
  ├── retriever.py → 向量存储与检索
  ├── llm.py      → AI 问答（含流式）
  ├── reader.py   → 文件解析
  └── static/index.html → 前端界面
```

---

> 本文档为 WebMind 项目代码教学的第二部分。建议配合[《RAG 概念教学》]() Part 1 一起学习。
> 动手实践是最好的学习方法——读完每个文件后，用 `python -i app.py` 进入交互模式逐行测试。
