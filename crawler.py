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
    for tag in soup(["script", "style", "nav", "footer", "noscript"]):
        tag.decompose()

    # 方法一：找文章主体容器
    main = _find_main_content(soup, url)

    # 方法二：如果容器提取的内容太短，用 p 标签提取作为兜底
    content_text = _extract_text(main)
    if len(content_text) < 300:
        p_text = _extract_from_p_tags(soup)
        if len(p_text) > len(content_text):
            content_text = p_text

    if not content_text.strip():
        raise ValueError("该网页没有可提取的正文内容")

    return content_text


def _extract_text(element) -> str:
    """从元素中提取整理后的文本"""
    raw_text = element.get_text(separator="\n", strip=True)
    lines = raw_text.split("\n")
    clean_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            if clean_lines and clean_lines[-1] != "":
                clean_lines.append("")
            continue
        if _is_noise(line):
            continue
        clean_lines.append(line)
    return "\n".join(clean_lines)


def _extract_from_p_tags(soup) -> str:
    """兜底方案：收集所有段落标签的文本"""
    tags = soup.find_all(["p", "h1", "h2", "h3", "h4", "h5", "h6"])
    text_parts = []
    for tag in tags:
        text = tag.get_text(strip=True)
        if text and len(text) > 10:
            text_parts.append(text)
    return "\n\n".join(text_parts)


def _find_main_content(soup, url: str = ""):
    """定位网页的文章主体区域，找不到则返回 body"""
    # 按优先级尝试各种容器
    candidates = []

    # 优先级1：article 标签
    for tag in soup.find_all("article"):
        candidates.append(tag)

    # 优先级2：各种国内新闻网站的内容容器
    content_selectors = [
        # 新浪
        {"id": "artibody"},
        {"class_": "article-body"},
        # 搜狐
        {"id": "sohu_content"},
        {"class_": "article-content"},
        # 腾讯
        {"id": "Cnt-Main-Article-QQ"},
        {"class_": "content-article"},
        # 网易
        {"class_": "post_content"},
        {"class_": "article-body"},
        # 凤凰
        {"id": "main_content"},
        # 头条
        {"class_": "article-content"},
        # 知乎
        {"class_": "Post-RichText"},
        {"class_": "RichText"},
        # 微信公众号
        {"id": "js_content"},
        # 通用
        {"class_": "article"},
        {"class_": "post-content"},
        {"class_": "entry-content"},
        {"class_": "post-body"},
        {"class_": "detail-content"},
        {"class_": "news-content"},
        {"class_": "news_text"},
        {"class_": "body_text"},
        {"class_": "text_content"},
    ]
    for sel in content_selectors:
        for tag in soup.find_all(attrs=sel):
            text_len = len(tag.get_text(strip=True))
            if text_len > 200:
                candidates.append(tag)

    # 返回内容最长的候选
    if candidates:
        return max(candidates, key=lambda t: len(t.get_text(strip=True)))

    # 兜底：返回 body
    body = soup.find("body")
    return body if body else soup


def _is_noise(line: str) -> bool:
    """判断一行文本是否为导航、广告等噪声"""
    if len(line) < 4:
        return True
    noise_keywords = [
        "Copyright", "版权", "All Rights",
        "责任编辑", "编辑：",
        "请点击", "点此", "推荐阅读", "相关文章", "广告",
        "分享到", "收藏", "点赞", "评论", "举报",
        "var ", "function(", "window.", "document.",
    ]
    for kw in noise_keywords:
        if kw in line:
            return True
    # 纯数字+少量字符的行（如时间、计数）
    letters = sum(1 for c in line if c.isalpha() or ord(c) > 127)
    if letters < 3:
        return True
    return False
