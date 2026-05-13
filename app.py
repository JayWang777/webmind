"""WebMind Flask 后端 — 提供 API 并托管前端页面"""
import base64
import json
import sys
from pathlib import Path

# 确保能导入同目录下的模块
sys.path.insert(0, str(Path(__file__).parent))

from flask import Flask, request, jsonify, send_from_directory, Response, stream_with_context
from crawler import crawl
from chunker import chunk
from retriever import Retriever
from llm import ask_llm, ask_llm_stream
from reader import read_file

app = Flask(__name__, static_folder="static", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 上传最大 16MB

UPLOAD_DIR = Path(__file__).parent / "uploads"

# 对话历史（内存中）
_history: list[tuple[str, str]] = []

# 网页标题持久化到文件
TITLES_FILE = Path(__file__).parent / "titles.json"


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


@app.route("/")
def index():
    """前端页面"""
    return send_from_directory("static", "index.html")


# ---------- API ----------

@app.route("/api/load", methods=["POST"])
def api_load():
    """加载网页到知识库"""
    global _history
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "请输入网址"}), 400

    try:
        text = crawl(url)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    chunks = chunk(text, url)

    retriever = Retriever()
    try:
        retriever.add_documents(chunks)
    except Exception as e:
        return jsonify({"error": f"存入知识库失败: {e}"}), 500

    # 从已爬文本中提取标题（一次请求完成，不另发 HTTP）
    title = _extract_title_from_text(text)
    if title:
        _titles[url] = title
        _save_titles(_titles)
    _history = []
    return jsonify({
        "ok": True,
        "title": title or "",
        "url": url,
        "chars": len(text),
        "chunks": len(chunks),
    })


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """上传本地文件到知识库"""
    global _history
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "请选择文件"}), 400

    # 保留原始文件名用于显示，生成 UUID 文件名避免中文问题
    display_name = file.filename
    suffix = Path(display_name).suffix
    import uuid
    safe_name = uuid.uuid4().hex + suffix
    UPLOAD_DIR.mkdir(exist_ok=True)
    filepath = UPLOAD_DIR / safe_name
    file.save(str(filepath))

    try:
        text = read_file(str(filepath))
    except ValueError as e:
        filepath.unlink(missing_ok=True)
        return jsonify({"error": str(e)}), 400

    chunks = chunk(text, display_name)

    retriever = Retriever()
    try:
        retriever.add_documents(chunks)
    except Exception as e:
        filepath.unlink(missing_ok=True)
        return jsonify({"error": f"存入知识库失败: {e}"}), 500

    filepath.unlink(missing_ok=True)  # 用完即删
    _titles[display_name] = display_name
    _save_titles(_titles)
    _history = []
    return jsonify({"ok": True, "title": display_name, "chars": len(text), "chunks": len(chunks)})


@app.route("/api/ask", methods=["POST"])
def api_ask():
    """提问"""
    global _history
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "请输入问题"}), 400

    retriever = Retriever()
    if retriever.is_empty:
        return jsonify({"error": "知识库为空，请先加载网页"}), 400

    source = (data.get("source") or "").strip() or None
    docs = retriever.query(question, source=source)
    texts = [d["text"] for d in docs]
    try:
        answer = ask_llm(question, texts, _history)
    except Exception as e:
        return jsonify({"error": f"API 请求失败: {e}"}), 500

    _history.append((question, answer))
    return jsonify({"answer": answer, "sources": docs})


@app.route("/api/ask/stream", methods=["POST"])
def api_ask_stream():
    """流式提问——SSE 实时返回"""
    global _history
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "请输入问题"}), 400

    retriever = Retriever()
    if retriever.is_empty:
        return jsonify({"error": "知识库为空，请先加载网页"}), 400

    source = (data.get("source") or "").strip() or None
    docs = retriever.query(question, source=source)
    texts = [d["text"] for d in docs]

    def generate():
        full_parts = []
        try:
            for chunk in ask_llm_stream(question, texts, _history):
                full_parts.append(chunk)
                yield f"data: {chunk}\n\n"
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
            rendered = markdown.markdown(full_text, extensions=["tables", "fenced_code"])
            encoded = base64.b64encode(rendered.encode("utf-8")).decode("ascii")
            yield f"data: [RENDERED]{encoded}\n\n"
        except Exception:
            pass
        _history.append((question, full_text))

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/api/status", methods=["GET"])
def api_status():
    """返回知识库状态"""
    retriever = Retriever()
    sources = retriever.get_sources()
    return jsonify({
        "count": retriever.count(),
        "sources": [{"url": s, "title": _titles.get(s, "")} for s in sources],
        "is_empty": retriever.is_empty,
    })


@app.route("/api/delete", methods=["POST"])
def api_delete():
    """删除指定来源"""
    data = request.get_json(silent=True) or {}
    source = (data.get("source") or "").strip()
    if not source:
        return jsonify({"error": "请指定要删除的网页"}), 400
    retriever = Retriever()
    retriever.remove_source(source)
    _titles.pop(source, None)
    _save_titles(_titles)
    return jsonify({"ok": True})


@app.route("/api/reset", methods=["POST"])
def api_reset():
    """清空知识库"""
    global _history, _titles
    retriever = Retriever()
    retriever.reset()
    _history = []
    _titles = {}
    _save_titles(_titles)
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
