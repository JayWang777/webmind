"""API 请求模型 —— Pydantic 校验，供路由层使用"""

from pydantic import BaseModel


class LoadReq(BaseModel):
    url: str = ""


class AskReq(BaseModel):
    question: str = ""
    source: str | None = None
    session_id: str | None = None  # 用于多轮对话隔离


class DeleteReq(BaseModel):
    source: str = ""
