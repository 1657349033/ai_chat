from dataclasses import dataclass
from typing import Optional, Any


@dataclass
class ApiResponse:
    """
    API 统一响应实体类
    封装通用的响应格式，包含状态码、提示信息、数据体
    """
    # 响应状态码（如 200 成功、500 服务器错误、400 参数错误等）
    code: int
    # 响应提示信息
    message: str
    # 响应数据体（可选，默认 None）
    data: Optional[Any] = None

    def to_dict(self) -> dict:
        """
        将响应实体转换为字典格式（用于接口返回）
        :return: 标准化的响应字典
        """
        return {
            "code": self.code,
            "message": self.message,
            "data": self.data
        }

    # 封装常用的快捷方法，简化使用
    @classmethod
    def success(cls, data: Any = None, message: str = "操作成功") -> "ApiResponse":
        """
        快捷创建成功响应
        :param data: 响应数据
        :param message: 成功提示信息
        :return: 成功响应实体
        """
        return cls(code=200, message=message, data=data)

    @classmethod
    def server_error(cls, message: str = "服务器内部错误", data: Any = None) -> "ApiResponse":
        """
        快捷创建 500 服务器内部错误响应
        :param message: 错误提示信息
        :param data: 可选的错误附加数据
        :return: 500 错误响应实体
        """
        return cls(code=500, message=message, data=data)

    @classmethod
    def bad_request(cls, message: str = "请求参数错误", data: Any = None) -> "ApiResponse":
        """
        快捷创建 400 参数错误响应（扩展示例）
        """
        return cls(code=400, message=message, data=data)
