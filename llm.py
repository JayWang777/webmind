import json
import logging
import time

import requests

from config import settings
from cache import get_llm, make_llm_key, set_llm

logger = logging.getLogger("webmind.llm")

DEEPSEEK_API_KEY = settings.deepseek_api_key
DEEPSEEK_BASE_URL = settings.deepseek_base_url
MODEL = settings.deepseek_model


def _estimate_tokens(text: str) -> int:
    """粗略估算 token 数量（中文约 1.5 字/token，英文约 3.5 字符/token）"""
    import re

    chinese_chars = len(re.findall(r"[一-鿿]", text))
    ascii_chars = len(re.sub(r"[一-鿿\s]", "", text))
    return chinese_chars * 2 + ascii_chars // 3


def _build_messages(
    question: str, context: list[str], history: list[tuple[str, str]] | None = None
) -> list[dict]:
    """构建 API 请求的消息列表"""
    # 给每段文档编号，便于引文标注
    if context:
        labeled = "\n\n".join(f"[{i + 1}] {t}" for i, t in enumerate(context))
        context_text = f"以下是需要参考的文档内容（编号 [1] [2] ...）：\n\n{labeled}"
    else:
        context_text = "无相关内容"

    messages = [
        {
            "role": "system",
            "content": (
                "你是 WebMind，一个专业的文档分析助手。\n\n"
                "【引用规范】\n"
                "回答中所有事实性陈述必须标注来源编号。在句末用方括号标注来自哪段文档，"
                "如 `内容[1]`。引用多段时用逗号分隔，如 `内容[1][2]`。\n"
                "没有引用标注的内容视为你的推测，请明确说明。\n\n"
                "【格式规范】\n"
                "1. 用 ## 或 ### 分小节（如 ## 核心要点、## 详细分析、## 总结）\n"
                "2. 关键结论、重要名词用 **粗体** 标出\n"
                "3. 多条信息用列表呈现；对比信息用表格\n"
                "4. 不同段落之间留空行\n\n"
                "【内容规范】\n"
                "1. 基于文档内容回答，不能编造\n"
                "2. 区分文档已有内容和你的分析\n"
                '3. 信息不足时说"资料中未找到相关信息"\n'
                "4. 用中文回答\n\n"
                "【示例】\n"
                "## 核心内容\n"
                "文章指出 **XXX** 是行业趋势。关键数据：\n\n"
                "| 指标 | 数据 |\n"
                "|------|------|\n"
                "| A    | 100  |\n\n"
                "## 分析\n"
                "从文档可以推断[1][2]，...\n"
            ),
        },
    ]

    messages.append({"role": "user", "content": context_text})
    messages.append(
        {"role": "assistant", "content": "好的，我已阅读文档内容，请提问。"}
    )

    # 注意：历史对话不传给 LLM，避免跨来源污染。
    # Query 改写阶段已利用历史做完了指代消解，传入的问题是独立完整的。
    messages.append({"role": "user", "content": question})
    return messages


# ── Query 改写 ──────────────────────────────────

_REWRITE_SYSTEM_PROMPT = (
    "你是一个问题改写助手。你的任务是把对话中的最新问题改写为独立完整的问题。\n\n"
    "规则：\n"
    "1. 补全代词指代（它、他们、这个、那个、前者、后者等）\n"
    "2. 补全省略的内容（用户没说但从前文能推断出的部分）\n"
    "3. 保持原意，不要添加历史中没有的信息\n"
    "4. 只输出改写后的问题，不要解释，不要前缀\n"
    "5. 如果当前问题已经是独立完整的，直接原样输出\n"
    "6. 用中文输出"
)


def rewrite_question(
    question: str, history: list[tuple[str, str]] | None = None
) -> str:
    """根据对话历史改写成独立完整的问题

    无历史时直接返回原问题，不做多余 API 调用。
    """
    if not history or len(history) == 0:
        return question

    # 只取最近 2 轮对话作为上下文
    recent_history = history[-2:]

    # 构建改写用的历史文本
    history_lines = []
    for q, a in recent_history:
        summary = a[:200]  # 回答太长时截断
        history_lines.append(f"用户：{q}\n助手：{summary}")
    history_text = "\n\n".join(history_lines)

    messages = [
        {"role": "system", "content": _REWRITE_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"对话历史：\n{history_text}\n\n当前问题：{question}\n\n改写后：",
        },
    ]

    try:
        resp = requests.post(
            f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL,
                "messages": messages,
                "temperature": 0,
                "max_tokens": 256,
            },
            timeout=15,
        )
        resp.raise_for_status()
        rewritten = resp.json()["choices"][0]["message"]["content"].strip()
        logger.info("Query 改写: 「%s」→「%s」", question[:40], rewritten[:60])
        return rewritten
    except Exception as e:
        logger.warning("Query 改写失败 (%s)，使用原问题", e)
        return question


def ask_llm(
    question: str, context: list[str], history: list[tuple[str, str]] | None = None
) -> str:
    """根据文档片段回答问题"""
    if not DEEPSEEK_API_KEY:
        raise ValueError("请在 .env 文件中配置 DEEPSEEK_API_KEY")

    messages = _build_messages(question, context, history)
    context_tokens = sum(_estimate_tokens(m["content"]) for m in messages)

    # ---- LLM 缓存命中 ----
    cache_key = make_llm_key(question, context, history)
    cached = get_llm(cache_key)
    if cached is not None:
        logger.info("LLM 缓存命中  model=%s 上下文=%d段", MODEL, len(context))
        return cached

    logger.info(
        "LLM 请求（一次性）model=%s 上下文=%d段 估算=%dtoken",
        MODEL,
        len(context),
        context_tokens,
    )

    t0 = time.perf_counter()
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
            "max_tokens": 4096,
            "stream": False,
        },
        timeout=60,
    )
    resp.raise_for_status()
    result = resp.json()
    cost_s = time.perf_counter() - t0

    content = result["choices"][0]["message"]["content"]
    usage = result.get("usage", {})
    logger.info(
        "LLM 响应（一次性）耗时=%.1fs 输出=%d字 输入token=%s 输出token=%s",
        cost_s,
        len(content),
        usage.get("prompt_tokens", "?"),
        usage.get("completion_tokens", "?"),
    )

    # 写入缓存
    set_llm(cache_key, content, settings.redis_llm_ttl)
    return content


def ask_llm_stream(
    question: str, context: list[str], history: list[tuple[str, str]] | None = None
):
    """流式问答——逐块返回 AI 回答内容"""
    if not DEEPSEEK_API_KEY:
        raise ValueError("请在 .env 文件中配置 DEEPSEEK_API_KEY")

    messages = _build_messages(question, context, history)
    context_tokens = sum(_estimate_tokens(m["content"]) for m in messages)

    # ---- LLM 缓存命中（模拟流式输出） ----
    cache_key = make_llm_key(question, context, history)
    cached = get_llm(cache_key)
    if cached is not None:
        logger.info("LLM 缓存命中（流式）model=%s 上下文=%d段", MODEL, len(context))
        # 模拟流式：按 20 字一块 yield 出去，前端表现一致
        chunk_size = 20
        for i in range(0, len(cached), chunk_size):
            yield cached[i : i + chunk_size]
        return

    logger.info(
        "LLM 请求（流式）model=%s 上下文=%d段 估算=%dtoken",
        MODEL,
        len(context),
        context_tokens,
    )

    t0 = time.perf_counter()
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
            "max_tokens": 4096,
            "stream": True,
        },
        timeout=120,
        stream=True,
    )
    resp.raise_for_status()

    output_parts: list[str] = []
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
                    output_parts.append(content)
                    yield content
            except json.JSONDecodeError:
                continue

    cost_s = time.perf_counter() - t0
    full_content = "".join(output_parts)
    logger.info("LLM 响应（流式）耗时=%.1fs 输出=%d字", cost_s, len(full_content))

    # 写入缓存
    if full_content:
        set_llm(cache_key, full_content, settings.redis_llm_ttl)
