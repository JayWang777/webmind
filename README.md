# WebMind

网页知识问答工具——输入链接或上传文件，AI 帮你读懂内容。

## 功能

- 加载**网页链接**到知识库，对其内容自由提问
- 上传 **PDF / TXT / Markdown** 文件，自动解析
- **Web 界面**（浏览器里用的聊天工具）和 **CLI 命令行** 两种使用方式
- 流式回答 + Markdown 渲染 + 对话历史
- PDF 表格自动转 Markdown

## 快速开始

### 1. 下载项目

```bash
git clone <你的仓库地址>
cd webmind
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API Key

```bash
copy .env.example .env   # Windows
cp .env.example .env      # Mac / Linux
```

编辑 `.env`，填入你的 [DeepSeek API Key](https://platform.deepseek.com/)：

```
DEEPSEEK_API_KEY=sk-你的Key
```

### 4. 启动

**Web 界面（推荐）：**
```bash
python app.py
```
浏览器打开 `http://127.0.0.1:5000`

**命令行模式：**
```bash
python main.py
```

> 首次运行会下载 embedding 模型（约 30MB），之后不再下载。

## 使用说明

### Web 界面

| 操作 | 方式 |
|------|------|
| 加载网页 | 左侧输入网址，点"加载到知识库" |
| 上传文件 | 左侧选择 PDF / TXT / MD 文件 |
| 提问 | 底部输入框打字发送 |
| 聚焦单篇 | 点击左侧某个网页，只在那一篇里搜索 |
| 删除网页 | 鼠标悬停，点 × |
| 清空对话 | 顶部"清空对话"按钮 |

### CLI 命令

| 命令 | 说明 |
|------|------|
| `python main.py load <url>` | 加载网页 |
| `python main.py ask <问题>` | 提问 |
| `python main.py status` | 查看状态 |
| `python main.py reset` | 清空知识库 |
| `python main.py` | 交互模式 |

## 项目结构

```
├── app.py          # Flask Web 后端
├── main.py         # CLI 入口
├── crawler.py      # 网页爬取与正文提取
├── chunker.py      # 文本分块
├── retriever.py    # Embedding + ChromaDB 向量检索
├── llm.py          # DeepSeek API 调用
├── reader.py       # PDF / TXT / MD 文件解析
├── static/         # Web 前端页面
├── tests/          # 测试
└── chroma_db/      # 向量数据库（运行时生成）
```

## 技术栈

- Python 3.10+
- DeepSeek API（LLM）
- BAAI/bge-small-zh-v1.5（本地 Embedding 模型）
- ChromaDB（向量数据库）
- Flask + HTML/CSS（Web 界面）
- BeautifulSoup（网页解析）
- pdfplumber（PDF 解析）

## License

MIT
