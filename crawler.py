import requests
from bs4 import BeautifulSoup


def crawl(url: str) -> str:
    """下载网页并提取正文纯文本"""
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
    except requests.RequestException:
        raise ValueError(f"无法访问网页: {url}")

    resp.encoding = resp.apparent_encoding
    soup = BeautifulSoup(resp.text, "html.parser")

    # 移除不需要的标签
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    # 提取正文标签
    tags = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li"])
    text_parts = []
    for tag in tags:
        content = tag.get_text(strip=True)
        if content:
            text_parts.append(content)

    text = "\n\n".join(text_parts)
    if not text.strip():
        raise ValueError("该网页没有可提取的正文内容")

    return text
