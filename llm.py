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
                "你是一个文档问答助手。根据以下文档内容回答问题。\n"
                "如果文档中没有相关信息，只说\"资料中未找到相关信息\"。\n"
                "不要编造答案。用中文回答。"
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
