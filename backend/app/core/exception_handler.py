"""
统一异常处理
"""
from fastapi import Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from backend.app.core.log_config import log
from backend.app.core.exceptions import BusinessException

async def http_exception_handler(request: Request, exc: HTTPException):
    """
    处理 HTTPException
    """
    log.warning(f"HTTP异常: {exc.detail}")

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.status_code,
            "message": exc.detail,
            "data": None
        }
    )



async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
     处理参数异常
    :param request:
    :param exc:
    :return:
    """
    error_msg = exc.errors()[0]["msg"]

    return JSONResponse(
        status_code=422,
        content={
            "code": 422,
            "message": error_msg,
            "data": None
        }
    )

async def global_exception_handler(request: Request, exc: Exception):
    """
    处理所有未捕获异常
    """
    log.error(f"系统异常: {str(exc)}", exc_info=True)

    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "message": "服务器内部错误",
            "data": None
        }
    )
async def business_exception_handler(request: Request, exc: BusinessException):
    """
     自定义业务逻辑异常
     """
    log.error(f"business_exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=200,
        content={
            "code": exc.code,
            "message": exc.message,
            "data": None
        }
    )