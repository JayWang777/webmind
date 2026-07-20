# ============================================================
# WebMind — 企业级 RAG 问答服务
# 单阶段构建：可靠、易维护
# ============================================================

FROM python:3.12-slim

WORKDIR /app

# 安装编译依赖（sentence-transformers / chromadb 需要 C 扩展）
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 提前安装 PyTorch CPU 版（避免自动下载 GPU 版）
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

# 安装项目依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 持久化目录（生产环境建议挂载外部卷）
RUN mkdir -p chroma_db_v2 uploads

EXPOSE 5000

# 默认以 JSON 日志格式启动
ENV LOG_FORMAT=json
ENV PYTHONUNBUFFERED=1

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "5000"]
