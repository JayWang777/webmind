import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
}


def crawl(url: str) -> str:
    """下载网页并提取正文纯文本"""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        raise ValueError(f"无法访问网页: {url}（{e}）")

    resp.encoding = resp.apparent_encoding
    soup = BeautifulSoup(resp.text, "html.parser")

    # 移除无关元素
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        tag.decompose()

    # 找到文章主体区域
    main = _find_main_content(soup)

    # 提取主体内的全部文本
    raw_text = main.get_text(separator="\n", strip=True)
    if not raw_text.strip():
        raise ValueError("该网页没有可提取的正文内容")

    # 整理：合并连续空行、去多余空白
    lines = raw_text.split("\n")
    clean_lines = []
    for line in lines:
        line = line.strip()
        # 过滤掉太短或明显是导航/广告的行
        if not line:
            if clean_lines and clean_lines[-1] != "":
                clean_lines.append("")
            continue
        if _is_noise(line):
            continue
        clean_lines.append(line)

    text = "\n".join(clean_lines)
    if not text.strip():
        raise ValueError("该网页没有可提取的正文内容")

    return text


def _find_main_content(soup):
    """定位网页的文章主体区域，找不到则返回整个 body"""
    # 优先：article 标签
    for tag in soup.find_all("article"):
        if len(tag.get_text(strip=True)) > 200:
            return tag

    # 常见文章内容容器（按 ID 或 class 匹配）
    selectors = [
        {"id": "artibody"},       # 新浪新闻
        {"id": "article"},
        {"class_": "article-content"},
        {"class_": "article"},
        {"class_": "content"},
        {"class_": "post-content"},
        {"class_": "entry-content"},
        {"class_": "post-body"},
        {"class_": "news-content"},
        {"class_": "detail-content"},
    ]
    for sel in selectors:
        tag = soup.find(attrs=sel)
        if tag and len(tag.get_text(strip=True)) > 100:
            return tag

    # 兜底：返回整个 body
    body = soup.find("body")
    if body:
        return body
    return soup


def _is_noise(line: str) -> bool:
    """判断一行文本是否为导航、广告等噪声"""
    if len(line) < 4:
        return True
    # 纯数字、版权声明、版权符号开头
    noise_keywords = [
        "Copyright", "版权", "All Rights", "var ", "function(",
        "window.", "document.", ".css(", ".js(", "<!--",
        "请点击", "点此", "推荐阅读", "相关文章", "广告",
        "分享到", "收藏", "点赞", "评论", "举报",
    ]
    for kw in noise_keywords:
        if kw in line:
            return True
    return False
