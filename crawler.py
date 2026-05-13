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

    # 提取标题和元数据（作者、时间等）
    meta_text = _extract_meta(soup)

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

    # 拼接：标题/元数据 + 正文
    parts = []
    if meta_text:
        parts.append(meta_text)
    parts.append(content_text)
    return "\n\n---\n\n".join(parts)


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


def get_title(url: str) -> str:
    """获取网页标题（不做完整爬取，仅提取标题）"""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException:
        return ""
    resp.encoding = resp.apparent_encoding
    soup = BeautifulSoup(resp.text, "html.parser")

    # 优先级 1：h1 标签
    h1 = soup.find("h1")
    if h1 and len(h1.get_text(strip=True)) > 2:
        return h1.get_text(strip=True)

    # 优先级 2：常见标题 class
    for sel in [{"class_": "article-title"}, {"class_": "main-title"}, {"class_": "title"}]:
        tag = soup.find(attrs=sel)
        if tag and len(tag.get_text(strip=True)) > 2:
            return tag.get_text(strip=True)

    # 优先级 3：title 标签
    t = soup.find("title")
    if t:
        # title 标签常包含网站名，如 "文章标题_新华网"，去掉后半部分
        raw = t.get_text(strip=True)
        for sep in [" - ", " | ", "_", "—"]:
            if sep in raw:
                raw = raw.split(sep)[0]
        return raw

    return ""


def _extract_meta(soup) -> str:
    """提取文章标题和元数据（作者、时间、来源等）"""
    lines = []

    # 标题：h1（最常见）
    h1 = soup.find("h1")
    if h1:
        title = h1.get_text(strip=True)
        if title and len(title) > 4:
            lines.append(f"标题：{title}")

    # 标题备选：特定 class
    if not lines:
        for tag in soup.find_all(attrs={"class": ["main-title", "article-title", "title"]}):
            t = tag.get_text(strip=True)
            if t and len(t) > 4:
                lines.append(f"标题：{t}")
                break

    # 标题备选：<title> 标签
    if not lines:
        t = soup.find("title")
        if t:
            raw = t.get_text(strip=True)
            # 去掉网站名称后缀
            for sep in [" - ", " | ", "_", "—"]:
                if sep in raw:
                    raw = raw.split(sep)[0]
            if raw and len(raw) > 2:
                lines.append(f"标题：{raw}")

    # 时间
    for tag in soup.find_all(["time", "span", "div"]):
        text = tag.get_text(strip=True)
        if _looks_like_datetime(text):
            lines.append(f"时间：{text}")
            break

    # 来源 / 作者
    for tag in soup.find_all(["span", "div", "p", "a"]):
        text = tag.get_text(strip=True)
        if "来源" in text or "作者" in text or "编辑" in text:
            if len(text) > 4 and len(text) < 50:
                lines.append(text)
                break

    return "\n".join(lines) if lines else ""


def _looks_like_datetime(text: str) -> bool:
    """判断文本是否像日期时间"""
    import re
    # 匹配 2026-05-13、2026年05月13日、05月13日、HH:MM 等
    patterns = [
        r"\d{4}[-/年]\d{1,2}[-/月]\d{1,2}",
        r"\d{1,2}月\d{1,2}日",
        r"\d{2}:\d{2}",
    ]
    for p in patterns:
        if re.search(p, text):
            return True
    return False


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
        "请点击", "点此", "推荐阅读", "相关文章", "广告",
        "分享到", "收藏", "点赞", "举报",
        "var ", "function(", "window.", "document.",
    ]
    for kw in noise_keywords:
        if kw in line:
            return True
    # 过滤太短的无意义行（如单个数字、符号）
    letters = sum(1 for c in line if c.isalpha() or ord(c) > 127)
    if letters < 2:
        return True
    return False
