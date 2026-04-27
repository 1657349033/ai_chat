from pydantic_settings import BaseSettings
from enum import Enum
from backend.app.utils.path_tool import  get_abs_path
ENV_FILE = get_abs_path(".env")


class ChatModelType(str, Enum):
    """
     聊天模型类型
    """
    OPEN_AI = "openai"
    OLLAMA = "ollama"

class Settings(BaseSettings):

    # 聊天模型APIkey
    CHAT_MODEL_API_KEY: str
    # 聊天模型baseurl
    CHAT_MODEL_BASE_URL: str
    # 聊天模型名称
    CHAT_MODEL_NAME: str

    # 数据库相关配置
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str

    # JWT settings
    SECRET_KEY: str = "your-secret-key"  # 在生产环境中使用安全的密钥
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # 百度apikey
    BAIDU_API_KEY: str
    # 百度搜索url
    BAIDU_SEARCH_URL: str

    # 项目名称
    PROJECT_NAME: str

    #Daytona 配置
    DAYTONA_API_KEY:str
    DAYTONA_API_URL:str

    # deepagent运行目录
    DEEP_AGENT_ROOR_DIR: str
    # deepagent最大执行次数
    RECURSION_LIMIT: int
    @property
    def DATABASE_URL(self) -> str:
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    class Config:
        env_file = str(ENV_FILE)  # 使用绝对路径
        env_file_encoding = "utf-8"
        case_sensitive = True

settings = Settings() 