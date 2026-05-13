import os
import requests
from dotenv import load_dotenv

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")


def ask_llm(question: str, context: list[str], history: list[tuple[str, str]] | None = None) -> str:
    """根据文档片段回答问题

    history: 之前的对话记录，每项为 (问题, 回答)
    """
    if not DEEPSEEK_API_KEY:
        raise ValueError("请在 .env 文件中配置 DEEPSEEK_API_KEY")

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
                "5. 用中文回答。"
            ),
        },
    ]

    # 先把文档内容作为一轮对话放进去
    messages.append({
        "role": "user",
        "content": f"以下是需要参考的文档内容：\n\n{context_text}",
    })
    messages.append({
        "role": "assistant",
        "content": "好的，我已经阅读了文档内容，请提问。",
    })

    # 插入历史对话
    if history:
        for q, a in history[-5:]:  # 保留最近 5 轮
            messages.append({"role": "user", "content": q})
            messages.append({"role": "assistant", "content": a})

    # 当前问题
    messages.append({"role": "user", "content": question})

    resp = requests.post(
        f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "messages": messages,
            "temperature": 0.3,
            "stream": False,
        },
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]
