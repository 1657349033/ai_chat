from typing import List, Dict
from pydantic import BaseModel
class ReasonRequest(BaseModel):
    messages: List[Dict[str, str]]
    user_id: int
class ChatMessage(BaseModel):
    messages: List[Dict[str, str]]
    user_id: int
    conversation_id: int
class CreateConversationRequest(BaseModel):
    user_id: int
class UpdateConversationNameRequest(BaseModel):
    name: str
