
"""
会话控制器
"""
from backend.app.core.exceptions import BusinessException
from backend.app.core.security import get_current_user
from backend.app.models.user import User
from backend.app.schemas.qyery import UpdateConversationNameRequest
from backend.app.services.conversation import ConversationService
from backend.app.schemas.api_response import ApiResponse
from backend.app.core.log_config import log
from fastapi import APIRouter, HTTPException, Depends
conversation_router = APIRouter()
@conversation_router.get("/health")
async def health_check():
    return {"status": "ok"}
@conversation_router.post("/")
async def create_conversation(current_user: User = Depends(get_current_user)):
    """创建新会话"""
    try:
        conversation = await ConversationService.create_conversation(current_user.id)
        return ApiResponse.success(data = conversation)
    except Exception as e:
        log.error(f"创建新会话失败: {str(e)}", exc_info=True)
        raise BusinessException(code=500, message=str(e))


@conversation_router.get("/")
async def get_user_conversations(current_user: User = Depends(get_current_user)):
    """获取用户的所有会话"""
    try:
        conversations = await ConversationService.get_user_conversations(current_user.id)
        return ApiResponse.success(data = conversations)
    except Exception as e:
        log.error(f"获取用户所有会话失败: {str(e)}", exc_info=True)
        raise BusinessException(code=500, detail=str(e))


@conversation_router.get("/{conversation_id}/messages")
async def get_conversation_messages(conversation_id: str, current_user: User = Depends(get_current_user)):
    """获取会话的所有消息"""
    try:
        messages = await ConversationService.get_conversation_messages(conversation_id, current_user.id)
        return ApiResponse.success(data = messages)
    except Exception as e:
        log.error(f"Error getting messages: {str(e)}", exc_info=True)
        raise BusinessException(code=500, detail=str(e))


@conversation_router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str,current_user: User = Depends(get_current_user)):
    """删除会话及其所有消息"""
    try:
        conversation_service = ConversationService()
        await conversation_service.delete_conversation(conversation_id)
        return ApiResponse.success(message="删除会话成功")
    except Exception as e:
        log.error(f"删除会话失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@conversation_router.put("/name")
async def update_conversation_name(
        request: UpdateConversationNameRequest,
        user: User = Depends(get_current_user),
):
    """修改会话名称"""
    try:
        conversation_service = ConversationService()
        await conversation_service.update_conversation_name(request.conversation_id, request.name)
        return ApiResponse.success()
    except Exception as e:
        log.error(f"更新会话名称失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

