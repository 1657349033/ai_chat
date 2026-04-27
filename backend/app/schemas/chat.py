from typing import Optional

from anthropic import BaseModel


class ChatRequest(BaseModel):
    query: str
    # 会话id 非必传
    conversation_id: Optional[str] = None

