from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, func
from backend.app.core.database import Base


class Message(Base):
    __tablename__ = "messages"

    id              = Column(String(36), primary_key=True, index=True)
    conversation_id = Column(String(36), index=True, comment="会话ID")
    sender          = Column(String(50), nullable=False, comment="发送者：user / assistant")
    content         = Column(Text, nullable=True, comment="纯文本内容，用于LLM上下文重建")
    parts           = Column(JSON, nullable=True, comment="结构化消息体，仅assistant消息有值，用于前端渲染")
    message_type    = Column(String(20), default="text", comment="消息类型，预留字段")
    created_at      = Column(DateTime, server_default=func.now(), comment="创建时间")