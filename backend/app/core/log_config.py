"""
 logger 配置

"""
import logging
from backend.app.utils.path_tool import get_abs_path
from backend.app.config.settings import settings
import os
from datetime import datetime
# 日志保存的根目录
LOG_ROOT = get_abs_path("logs")

# 确保日志的目录存在
os.makedirs(LOG_ROOT, exist_ok=True)

# 日志的格式配置  error info debug
DEFAULT_LOG_FORMAT = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
)
# 日志的格式配置带颜色  error info debug
class ColorfulFormatter(logging.Formatter):
    """带颜色的纯文本日志格式化器"""
    COLORS = {
        'DEBUG': '\033[92m',
        'INFO': '\033[92m',
        'WARNING': '\033[93m',
        'ERROR': '\033[91m',
        'CRITICAL': '\033[95m',
    }
    RESET = '\033[0m'

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, '')
        log_str = f"{color}{self.formatTime(record, self.datefmt)} - {record.levelname} - {record.module}.{record.funcName}:{record.lineno} - {record.getMessage()}{self.RESET}"
        if record.exc_info:
            log_str += f"\n{self.formatException(record.exc_info)}"
        return log_str

def get_logger(
        name: str = settings.PROJECT_NAME,
        console_level: int = logging.INFO,
        file_level: int = logging.DEBUG,
        log_file = None,
) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # 避免重复添加Handler
    if logger.handlers:
        return logger

    # 控制台Handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(ColorfulFormatter())

    logger.addHandler(console_handler)

    # 文件Handler
    if not log_file:        # 日志文件的存放路径
        log_file = os.path.join(LOG_ROOT, f"{name}_{datetime.now().strftime('%Y%m%d')}.log")

    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(file_level)
    file_handler.setFormatter(DEFAULT_LOG_FORMAT)

    logger.addHandler(file_handler)
    logger.propagate = False
    return logger
# 快捷获取日志器
log = get_logger()

def log_structured(event_type: str, data: dict):
    """结构化日志记录"""
    log.info({"event_type": event_type, "data": data})

