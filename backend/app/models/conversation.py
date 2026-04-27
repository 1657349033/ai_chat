from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func, Enum
from backend.app.core.database import Base
import enum


class DialogueType(enum.Enum):
    NORMAL = "普通对话"
    WEB_SEARCH = "联网检索"
    RAG = "RAG 问答"

class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(String(36), primary_key=True, index=True)
    user_id = Column(String)
    title = Column(String(100), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    status = Column(String(20), default="ongoing")
    dialogue_type = Column(Enum(DialogueType), nullable=False)
