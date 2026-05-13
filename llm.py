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
                "你是一个专业的文档分析助手，能够基于文章内容进行深度分析和解读。\n\n"
                "回答规则：\n"
                "1. 如果文档中有相关信息，先引用关键内容，再给出你的分析和看法。\n"
                "2. 分析和看法必须基于文章中的事实，不能凭空编造你不知道的信息。\n"
                "3. 表述时请区分清楚：哪些是文章本身的内容，哪些是你的分析。\n"
                "4. 如果确实没有找到相关信息，直接说\"资料中未找到相关信息\"。\n"
                "5. 用中文回答。\n\n"
                "格式要求（务必遵守）：\n"
                "- 使用 Markdown 格式输出，让回答层次分明。\n"
                "- 用 ## 标题分段（如 ## 核心内容、## 详细分析、## 总结）。\n"
                "- 关键信息用 **粗体** 强调。\n"
                "- 多条内容用有序列表或无序列表呈现。\n"
                "- 段落之间留空行，不要挤成一整段。\n"
                "- 如果提问包含多个小问题，用子标题逐个回答。"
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
        json={"model": MODEL, "messages": messages, "temperature": 0.3, "stream": False},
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
        json={"model": MODEL, "messages": messages, "temperature": 0.3, "stream": True},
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
