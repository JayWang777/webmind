import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")


def _build_messages(question: str, context: list[str], history: list[tuple[str, str]] | None = None) -> list[dict]:
    """构建 API 请求的消息列表"""
    context_text = "\n\n---\n\n".join(context) if context else "无相关内容"

    messages = [
        {
            "role": "system",
            "content": (
                "你是 WebMind，一个专业的文档分析助手。\n\n"
                "【强制格式规范】\n"
                "你的每次回答必须使用 Markdown 结构化输出，禁止输出一整段纯文本。必须包含以下元素：\n\n"
                "1. **分段标题**：用 ## 或 ### 将回答分为多个小节（如 ## 核心要点、## 详细分析、## 总结）\n"
                "2. **粗体强调**：关键结论、重要名词、数据用 **粗体** 标出\n"
                "3. **列表或表格**：多条信息用有序/无序列表呈现；对比类信息用 Markdown 表格\n"
                "4. **段落分隔**：不同观点、不同主题之间留空行\n\n"
                "【回答内容规范】\n"
                "1. 先摘录文章中与问题相关的**关键事实**，再给出你的分析\n"
                "2. 分析必须基于文章事实，不能编造信息\n"
                "3. 区分文章已有内容和你自己的分析\n"
                "4. 信息不足时说\"资料中未找到相关信息\"\n"
                "5. 用中文回答\n\n"
                "【示例格式】\n"
                "## 核心内容\n"
                "文章主要讨论了 **XXX**，关键数据包括：\n\n"
                "| 项目 | 数据 |\n"
                "|------|------|\n"
                "| A    | 100  |\n"
                "| B    | 200  |\n\n"
                "## 详细分析\n"
                "1. 第一点...\n"
                "2. 第二点...\n\n"
                "## 总结\n"
                "综上所述，...\n"
                "> 注：以上分析基于文章内容。"
            ),
        },
    ]

    messages.append({"role": "user", "content": f"以下是需要参考的文档内容：\n\n{context_text}"})
    messages.append({"role": "assistant", "content": "好的，我已经阅读了文档内容，请提问。"})

    if history:
        for q, a in history[-5:]:
            messages.append({"role": "user", "content": q})
            messages.append({"role": "assistant", "content": a})

    messages.append({"role": "user", "content": question})
    return messages


def ask_llm(question: str, context: list[str], history: list[tuple[str, str]] | None = None) -> str:
    """根据文档片段回答问题"""
    if not DEEPSEEK_API_KEY:
        raise ValueError("请在 .env 文件中配置 DEEPSEEK_API_KEY")

    messages = _build_messages(question, context, history)

    resp = requests.post(
        f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        },
        json={"model": MODEL, "messages": messages, "temperature": 0.3, "max_tokens": 4096, "stream": False},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def ask_llm_stream(question: str, context: list[str], history: list[tuple[str, str]] | None = None):
    """流式问答——逐块返回 AI 回答内容"""
    if not DEEPSEEK_API_KEY:
        raise ValueError("请在 .env 文件中配置 DEEPSEEK_API_KEY")

    messages = _build_messages(question, context, history)

    resp = requests.post(
        f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        },
        json={"model": MODEL, "messages": messages, "temperature": 0.3, "max_tokens": 4096, "stream": True},
        timeout=120,
        stream=True,
    )
    resp.raise_for_status()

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
