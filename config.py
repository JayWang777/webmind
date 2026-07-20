"""统一配置管理 —— 基于 pydantic-settings，集中读取 .env 与环境变量

所有模块的配置来源收敛到这里：API Key、模型名、路径、Embedding 镜像等。
其他模块统一 `from config import settings` 获取，不再各自散读 os.getenv。
"""

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).parent


class Settings(BaseSettings):
    # ---------- LLM (DeepSeek) ----------
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # ---------- Embedding / 向量库 ----------
    # Hugging Face 国内镜像（解决 huggingface.co 被屏蔽的问题）
    hf_endpoint: str = "https://hf-mirror.com"
    embed_model: str = "BAAI/bge-small-zh-v1.5"
    chroma_dir: str = str(BASE_DIR / "chroma_db_v2")

    # ---------- 服务 ----------
    host: str = "127.0.0.1"
    port: int = 5000
    max_upload: int = 16 * 1024 * 1024  # 上传最大 16MB
    log_level: str = "INFO"
    # 日志格式: "text" 本地开发（带颜色标记），"json" 生产环境（Docker 用）
    log_format: str = "text"

    # ---------- 检索 / 重排 ----------
    rerank_threshold: float = 0  # 相关度阈值（设为 0 即关闭），低于此值时告知用户未找到

    # ---------- Redis 缓存 ----------
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_db: int = 0
    redis_llm_ttl: int = 3600  # LLM 响应缓存 TTL（秒），默认 1 小时
    redis_retrieval_ttl: int = 300  # 检索结果缓存 TTL（秒），默认 5 分钟

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

# ---------- HuggingFace 环境变量 ----------
# 模型缓存重定向到 W 盘（C 盘空间紧张时很有用）
os.environ.setdefault("HF_HOME", "W:\\Claude\\hf_cache")
# Embedding 镜像必须在 sentence_transformers 导入前生效，故在此提前写入环境变量
os.environ.setdefault("HF_ENDPOINT", settings.hf_endpoint)
