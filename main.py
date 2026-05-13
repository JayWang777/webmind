import argparse
from crawler import crawl
from chunker import chunk
from retriever import Retriever
from llm import ask_llm


def cmd_load(url: str):
    """加载网页"""
    print(f"正在加载: {url}")
    try:
        text = crawl(url)
        print(f"已提取 {len(text)} 字符")
    except ValueError as e:
        print(f"错误: {e}")
        return

    chunks = chunk(text, url)
    print(f"已切分为 {len(chunks)} 个片段")

    retriever = Retriever()
    retriever.reset()  # 清空旧数据，只保留当前网页
    try:
        retriever.add_documents(chunks)
        print(f"已存入知识库，可以开始提问了！")
    except Exception as e:
        print(f"存入知识库失败: {e}")


def cmd_ask(question: str):
    """提问"""
    retriever = Retriever()
    if retriever.is_empty:
        print("知识库为空，请先用 load 命令加载网页")
        return

    print("正在检索...")
    docs = retriever.query(question)
    texts = [d["text"] for d in docs]
    print(f"找到 {len(texts)} 个相关片段")

    print("正在思考...")
    try:
        answer = ask_llm(question, texts)
        print(f"\n回答:\n{answer}")
    except ValueError as e:
        print(f"错误: {e}")
    except Exception as e:
        print(f"API 请求失败: {e}")


def cmd_status():
    """查看当前状态"""
    retriever = Retriever()
    if retriever.is_empty:
        print("知识库为空，请先用 load 命令加载网页")
        return
    count = retriever.count()
    print(f"知识库状态:")
    print(f"  文档片段数: {count}")
    sources = retriever.get_sources()
    print(f"  已加载的网页:")
    for s in sources:
        print(f"    - {s}")


def cmd_reset():
    """清空知识库"""
    retriever = Retriever()
    retriever.reset()
    print("知识库已清空")


def interactive_mode():
    """交互式对话模式"""
    print("WebMind 交互模式（输入 exit 退出）")
    retriever = Retriever()
    history = []  # 对话历史，每项为 (问题, 回答)

    while True:
        try:
            cmd = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not cmd:
            continue
        if cmd.lower() in ("exit", "quit"):
            print("再见！")
            break
        if cmd.lower().startswith("load "):
            url = cmd[5:].strip()
            if not url:
                print("用法: load <url>")
                continue
            print(f"正在加载: {url}")
            try:
                text = crawl(url)
                print(f"已提取 {len(text)} 字符")
            except ValueError as e:
                print(f"错误: {e}")
                continue
            chunks = chunk(text, url)
            print(f"已切分为 {len(chunks)} 个片段")
            retriever.reset()
            history.clear()  # 加载新网页时清空历史
            try:
                retriever.add_documents(chunks)
                print("已存入知识库，可以开始提问了！")
            except Exception as e:
                print(f"存入知识库失败: {e}")
        else:
            if retriever.is_empty:
                print("知识库为空，请先用 load <url> 加载网页")
                continue
            print("正在检索...")
            docs = retriever.query(cmd)
            texts = [d["text"] for d in docs]
            print(f"找到 {len(texts)} 个相关片段")
            print("正在思考...")
            try:
                answer = ask_llm(cmd, texts, history)
                print(f"\n回答:\n{answer}")
                history.append((cmd, answer))
            except Exception as e:
                print(f"错误: {e}")


def main():
    parser = argparse.ArgumentParser(description="WebMind - 网页知识问答工具")
    parser.add_argument("command", nargs="?", help="命令: load / ask / status / reset")
    parser.add_argument("arg", nargs="?", help="命令参数")

    args = parser.parse_args()

    if not args.command:
        interactive_mode()
        return

    if args.command == "load":
        if not args.arg:
            print("用法: python main.py load <url>")
            return
        cmd_load(args.arg)
    elif args.command == "ask":
        if not args.arg:
            print("用法: python main.py ask <问题>")
            return
        cmd_ask(args.arg)
    elif args.command == "status":
        cmd_status()
    elif args.command == "reset":
        cmd_reset()
    else:
        print(f"未知命令: {args.command}")
        print("可用命令: load / ask / status / reset")


if __name__ == "__main__":
    try:
        main()
    except KeyError as e:
        if "_type" in str(e):
            print("错误: ChromaDB 与当前 Python 版本不兼容。")
            print("解决方法: 删除 chroma_db 目录后重试：")
            print("  rd /s chroma_db")
        else:
            print(f"程序内部错误: {e}")
    except Exception as e:
        print(f"程序出错: {e}")
