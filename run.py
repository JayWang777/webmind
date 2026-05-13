"""WebMind 桌面启动器 — 启动 Flask 服务器并自动打开浏览器"""
import sys
import threading
import webbrowser
from app import app


def open_browser():
    webbrowser.open("http://127.0.0.1:5000")


if __name__ == "__main__":
    threading.Timer(1.0, open_browser).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
