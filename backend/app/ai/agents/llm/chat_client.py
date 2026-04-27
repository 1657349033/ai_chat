from abc import ABC
from typing import Optional

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_community.chat_models import ChatTongyi
from langchain_openai import ChatOpenAI
from backend.app.config.settings import settings
from backend.app.core.log_config import log
class BaseModelFactory(ABC):
    def generator(self) -> Optional[BaseChatModel | Embeddings]:
        pass

class ChatModel(BaseModelFactory):
    def generator(self) -> Optional[BaseChatModel | Embeddings]:
        chat_model =  ChatOpenAI(
            model=settings.CHAT_MODEL_NAME,
            api_key=settings.CHAT_MODEL_API_KEY,
            base_url=settings.CHAT_MODEL_BASE_URL,
        )
        log.info("[聊天模型初始化完成: %s]", chat_model.model_name)
        return chat_model

chat_model_client = ChatModel().generator()