"""WebMind Flask 后端 — 提供 API 并托管前端页面"""
import sys
from pathlib import Path

# 确保能导入同目录下的模块
sys.path.insert(0, str(Path(__file__).parent))

from flask import Flask, request, jsonify, send_from_directory
from crawler import crawl
from chunker import chunk
from retriever import Retriever
from llm import ask_llm

app = Flask(__name__, static_folder="static", static_url_path="")

# 对话历史（内存中，重启丢失）
_history: list[tuple[str, str]] = []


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

    _history = []
    return jsonify({"ok": True, "chars": len(text), "chunks": len(chunks)})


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
    try:
        answer = ask_llm(question, docs, _history)
    except Exception as e:
        return jsonify({"error": f"API 请求失败: {e}"}), 500

    _history.append((question, answer))
    return jsonify({"answer": answer, "sources": docs})


@app.route("/api/status", methods=["GET"])
def api_status():
    """返回知识库状态"""
    retriever = Retriever()
    return jsonify({
        "count": retriever.count(),
        "sources": retriever.get_sources(),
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
    return jsonify({"ok": True})


@app.route("/api/reset", methods=["POST"])
def api_reset():
    """清空知识库"""
    global _history
    retriever = Retriever()
    retriever.reset()
    _history = []
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
