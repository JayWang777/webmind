"""WebMind FastAPI 后端 — 提供 API 并托管前端页面

从 Flask 轻量迁移而来：所有路由 URL、请求/响应 JSON 结构保持不变，前端无需改动。
底层 RAG 管线（crawler / reader / chunker / retriever / llm）未做任何改动。
"""

import base64
import json
import shutil
import sys
import uuid
from pathlib import Path

import numpy as np

# 确保能导入同目录下的模块
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI, File, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from config import settings
from core.logging import RequestLoggingMiddleware, setup_logging
from schemas import AskReq, DeleteReq, LoadReq
from cache import (
    get_retrieval,
    invalidate_source,
    make_retrieval_key,
    set_retrieval,
)
from crawler import crawl
from chunker import chunk
from retriever import Retriever
from llm import ask_llm, ask_llm_stream, rewrite_question
from reader import read_file
from rag.hybrid import HybridRetriever
from rag.rerank import rerank_hybrid

setup_logging(settings.log_level, settings.log_format)

app = FastAPI(title="WebMind API", description="网页知识问答工具", version="1.0")
app.add_middleware(RequestLoggingMiddleware)

STATIC_DIR = Path(__file__).parent / "static"
UPLOAD_DIR = Path(__file__).parent / "uploads"
TITLES_FILE = Path(__file__).parent / "titles.json"

# 对话历史（session 隔离——每个 session_id 有独立的对话上下文）
_history: dict[str, list[tuple[str, str]]] = {}


def _get_or_create_session(session_id: str) -> list[tuple[str, str]]:
    """获取或创建 session 对话历史"""
    return _history.setdefault(session_id, [])


def _retrieve_and_rerank(question: str, source: str | None) -> list[dict]:
    """混合检索 + Rerank 重排 + 缓存（三个步骤合一）"""
    cache_key = make_retrieval_key(question, source, top_k=5)
    docs = get_retrieval(cache_key)
    if docs is not None:
        return docs
    hybrid = HybridRetriever()
    candidates = hybrid.query(question, top_k=15, source=source)
    docs = rerank_hybrid(candidates, question, top_k=5)
    if docs:
        set_retrieval(cache_key, _to_json_safe(docs), settings.redis_retrieval_ttl)
    return docs


def _to_json_safe(obj):
    """递归把 numpy 类型转成 Python 原生类型，避免 JSON 序列化报错"""
    if isinstance(obj, dict):
        return {k: _to_json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_json_safe(v) for v in obj]
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, np.bool_):
        return bool(obj)
    return obj


# ---------- 标题持久化 ----------
def _load_titles() -> dict[str, str]:
    try:
        with open(TITLES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save_titles(titles: dict[str, str]):
    with open(TITLES_FILE, "w", encoding="utf-8") as f:
        json.dump(titles, f, ensure_ascii=False)


_titles = _load_titles()


def _extract_title_from_text(text: str) -> str:
    """从爬取的正文中提取标题（第一行"标题：xxx"）"""
    first_line = text.split("\n")[0].strip() if text else ""
    if first_line.startswith("标题："):
        return first_line[3:].strip()
    return ""


# ---------- 统一异常处理（保持 {"error": ...} 结构，前端兼容） ----------
@app.exception_handler(RequestValidationError)
async def _validation_handler(request, exc):
    return JSONResponse(status_code=400, content={"error": "请求参数格式错误"})


@app.exception_handler(Exception)
async def _global_handler(request, exc):
    return JSONResponse(status_code=500, content={"error": f"服务器内部错误: {exc}"})


# ---------- API ----------
@app.get("/health")
def health():
    """健康检查"""
    return {"status": "ok"}


@app.post("/api/load")
def api_load(req: LoadReq):
    """加载网页到知识库"""
    url = req.url.strip()
    if not url:
        return JSONResponse(status_code=400, content={"error": "请输入网址"})

    try:
        text = crawl(url)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})

    chunks = chunk(text, url)

    retriever = Retriever()
    try:
        retriever.add_documents(chunks)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"存入知识库失败: {e}"})

    # 从已爬文本中提取标题（一次请求完成，不另发 HTTP）
    title = _extract_title_from_text(text)
    if title:
        _titles[url] = title
        _save_titles(_titles)
    return {
        "ok": True,
        "title": title or "",
        "url": url,
        "chars": len(text),
        "chunks": len(chunks),
    }


@app.post("/api/upload")
def api_upload(file: UploadFile = File(...)):
    """上传本地文件到知识库"""
    if not file or not file.filename:
        return JSONResponse(status_code=400, content={"error": "请选择文件"})

    # 保留原始文件名用于显示，生成 UUID 文件名避免中文问题
    display_name = file.filename
    suffix = Path(display_name).suffix
    safe_name = uuid.uuid4().hex + suffix
    UPLOAD_DIR.mkdir(exist_ok=True)
    filepath = UPLOAD_DIR / safe_name
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 大小限制（与原 Flask MAX_CONTENT_LENGTH 对齐）
    if filepath.stat().st_size > settings.max_upload:
        filepath.unlink(missing_ok=True)
        return JSONResponse(status_code=400, content={"error": "文件超过 16MB 限制"})

    try:
        text = read_file(str(filepath))
    except ValueError as e:
        filepath.unlink(missing_ok=True)
        return JSONResponse(status_code=400, content={"error": str(e)})

    chunks = chunk(text, display_name)

    retriever = Retriever()
    try:
        retriever.add_documents(chunks)
    except Exception as e:
        filepath.unlink(missing_ok=True)
        return JSONResponse(status_code=500, content={"error": f"存入知识库失败: {e}"})

    filepath.unlink(missing_ok=True)  # 用完即删
    _titles[display_name] = display_name
    _save_titles(_titles)
    return {
        "ok": True,
        "title": display_name,
        "chars": len(text),
        "chunks": len(chunks),
    }


def _common_ask(req: AskReq):
    """问答公共前置逻辑：校验 + Query 改写 + 检索"""
    question = req.question.strip()
    if not question:
        return None, JSONResponse(status_code=400, content={"error": "请输入问题"})

    retriever = Retriever()
    if retriever.is_empty:
        return None, JSONResponse(
            status_code=400, content={"error": "知识库为空，请先加载网页"}
        )

    base_session = req.session_id or "default"
    source = (req.source or "").strip() or None
    # 按来源隔离对话上下文——切换到不同来源不会看到旧来源的历史
    session_id = f"{base_session}:{source}" if source else base_session
    session_history = _get_or_create_session(session_id)

    rewritten = rewrite_question(question, session_history)
    docs = _retrieve_and_rerank(rewritten, source)

    return (question, session_history, rewritten, source, docs), None


@app.post("/api/ask")
def api_ask(req: AskReq):
    """提问（一次性返回）"""
    result, error = _common_ask(req)
    if error:
        return error
    question, session_history, rewritten, _source, docs = result

    # 兜底阈值
    if not docs or docs[0].get("_rerank_score", 0) < settings.rerank_threshold:
        return {"answer": "未在资料中找到与问题相关的内容。", "sources": []}

    texts = [d["text"] for d in docs]
    try:
        answer = ask_llm(rewritten, texts, session_history)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"API 请求失败: {e}"})

    session_history.append((question, answer))
    return {"answer": answer, "sources": _to_json_safe(docs)}


@app.post("/api/ask/stream")
def api_ask_stream(req: AskReq):
    """流式提问——SSE 实时返回"""
    result, error = _common_ask(req)
    if error:
        return error
    question, session_history, rewritten, _source, docs = result

    # 兜底阈值：没有命中或分数太低 → 不调 LLM
    if not docs or docs[0].get("_rerank_score", 0) < settings.rerank_threshold:

        def _empty_stream():
            yield "data: 未在资料中找到与问题相关的内容。\n\n"

        return StreamingResponse(
            _empty_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    texts = [d["text"] for d in docs]

    def generate():
        full_parts = []
        try:
            for piece in ask_llm_stream(rewritten, texts, session_history):
                full_parts.append(piece)
                yield f"data: {piece}\n\n"
        except Exception as e:
            yield f"data: [ERROR]{e}\n\n"
        full_text = "".join(full_parts)
        # 添加来源引用
        if docs:
            refs = []
            for d in docs:
                src = d.get("source", "") or ""
                cid = d.get("chunk_id", 0)
                refs.append(f"{src}（第{cid + 1}段）")
            full_text += "\n\n---\n📎 参考来源：" + " · ".join(refs)
        # 后端渲染 Markdown → HTML，Base64 编码防止换行切断
        try:
            import markdown

            rendered = markdown.markdown(
                full_text, extensions=["tables", "fenced_code"]
            )
            encoded = base64.b64encode(rendered.encode("utf-8")).decode("ascii")
            yield f"data: [RENDERED]{encoded}\n\n"
        except Exception:
            pass
        session_history.append((question, full_text))

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/status")
def api_status():
    """返回知识库状态"""
    retriever = Retriever()
    sources = retriever.get_sources()
    return {
        "count": retriever.count(),
        "sources": [{"url": s, "title": _titles.get(s, "")} for s in sources],
        "is_empty": retriever.is_empty,
    }


@app.post("/api/delete")
def api_delete(req: DeleteReq):
    """删除指定来源"""
    source = req.source.strip()
    if not source:
        return JSONResponse(status_code=400, content={"error": "请指定要删除的网页"})
    retriever = Retriever()
    retriever.remove_source(source)
    _titles.pop(source, None)
    _save_titles(_titles)
    invalidate_source(source)  # 清除相关检索缓存
    return {"ok": True}


@app.post("/api/reset")
def api_reset():
    """清空知识库"""
    global _history, _titles
    retriever = Retriever()
    retriever.reset()
    _history = {}
    _titles = {}
    _save_titles(_titles)
    # 清除所有缓存
    from cache import get_client

    client = get_client()
    if client:
        try:
            client.flushdb()
        except Exception:
            pass
    return {"ok": True}


# ---------- 静态前端（挂载在最后，避免拦截上面的 API 路由） ----------
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.host, port=settings.port)
