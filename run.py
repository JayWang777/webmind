"""WebMind 桌面启动器 — 启动 Flask 服务器并自动打开浏览器"""
import sys
import os
import threading
import webbrowser


def _get_base_dir():
    """获取资源目录（兼容 PyInstaller 打包）"""
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


print("WebMind 正在启动...")
_base = _get_base_dir()
os.chdir(_base)

try:
    from app import app
except Exception as e:
    print(f"启动失败: {e}")
    input("按 Enter 退出...")
    sys.exit(1)


def open_browser():
    import time
    time.sleep(1.5)
    print("正在打开浏览器: http://127.0.0.1:5000")
    webbrowser.open("http://127.0.0.1:5000")


if __name__ == "__main__":
    threading.Timer(1.0, open_browser).start()
    print("服务已启动，按 Ctrl+C 退出")
    try:
        app.run(host="127.0.0.1", port=5000, debug=False)
    except KeyboardInterrupt:
        print("WebMind 已退出")
    except Exception as e:
        print(f"运行出错: {e}")
        input("按 Enter 退出...")
