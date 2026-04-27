import uuid
from typing import List, Dict, Optional
from backend.app.core.database import AsyncSessionLocal
from backend.app.models.conversation import Conversation, DialogueType
from backend.app.models.message import Message
from backend.app.core.log_config import log
from sqlalchemy import select, update


class ConversationService:
    @staticmethod
    def get_conversation_title(message: str, max_length: int = 20) -> str:
        """从消息中提取会话标题"""
        title = " ".join(message.split())
        if len(title) > max_length:
            title = title[:max_length] + "..."
        return title

    @staticmethod
    async def create_conversation(user_id: str) -> Conversation:
        async with AsyncSessionLocal() as db:
            # ✅ 加 with_for_update() 行锁，防止并发重复创建
            stmt = select(Conversation).where(
                Conversation.user_id == user_id,
                Conversation.title == "新会话"
            ).order_by(Conversation.created_at.desc()).with_for_update()

            result = await db.execute(stmt)
            existing_conversation = result.scalars().first()

            if existing_conversation:
                stmt = select(Message).where(
                    Message.conversation_id == existing_conversation.id
                )
                result = await db.execute(stmt)
                messages = result.scalars().all()

                if not messages:
                    log.info(f"Found unused new conversation {existing_conversation.id} for user {user_id}")
                    return existing_conversation

            conversation = Conversation(
                id  = str(uuid.uuid4()) ,
                user_id=user_id,
                title="新会话",
                dialogue_type=DialogueType.NORMAL
            )
            db.add(conversation)
            await db.commit()
            await db.refresh(conversation)

            log.info(f"Created new conversation {conversation.id} for user {user_id}")
            return conversation

    @staticmethod
    async def save_message(
        user_id: str,
        conversation_id: str,
        messages: List[Dict], 
        response: str
    ):
        """保存对话消息"""
        try:
            async with AsyncSessionLocal() as db:
                # 查询会话
                stmt = select(Conversation).where(Conversation.id == conversation_id)
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()
                
                if not conversation:
                    log.error(f"Conversation {conversation_id} not found")
                    return
                    
                # 查询现有消息数量
                stmt = select(Message).where(Message.conversation_id == conversation_id)
                result = await db.execute(stmt)
                messages_count = len(result.all())
                
                # 获取用户的问题内容
                user_content = next((msg["content"] for msg in messages if msg["role"] == "user"), "")
                
                # 如果是第一条消息，更新会话标题
                if messages_count == 0:
                    title = ConversationService.get_conversation_title(user_content)
                    conversation.title = title
                
                # 保存用户消息
                user_message = Message(
                    conversation_id=conversation_id,
                    sender="user",
                    content=user_content
                )
                db.add(user_message)
                
                # 保存助手回复
                assistant_message = Message(
                    conversation_id=conversation_id,
                    sender="assistant",
                    content=response
                )
                db.add(assistant_message)
                
                await db.commit()
                
        except Exception as e:
            log.error(f"Error saving conversation: {str(e)}", exc_info=True)
            log.error(f"Error details - user_id: {user_id}, conversation_id: {conversation_id}")
            log.error(f"Messages: {messages}")

    @staticmethod
    async def save_messages(
            messages: List[Message]
    ):
        """保存对话消息"""
        try:
            async with AsyncSessionLocal() as db:
                db.add_all(messages)
                await db.commit()
                log.info(f"Saved messages:{messages}")
        except Exception as e:
            log.error(f"Error saving messages: {str(e)}", exc_info=True)




    @staticmethod
    async def get_user_conversations(user_id: str) -> List[Dict]:
        """获取用户的所有会话"""
        try:
            async with AsyncSessionLocal() as db:
                # 查询用户的所有会话，排除标题为"新会话"的对话
                stmt = select(Conversation).where(
                    Conversation.user_id == user_id,
                    Conversation.title != "新会话"  # 添加这个条件
                ).order_by(Conversation.created_at.desc())
                
                result = await db.execute(stmt)
                conversations = result.scalars().all()
                
                return [
                    {
                        "id": conv.id,
                        "title": conv.title,
                        "created_at": conv.created_at.isoformat(),
                        "status": conv.status,
                        "dialogue_type": conv.dialogue_type.value
                    }
                    for conv in conversations
                ]
                
        except Exception as e:
            log.error(f"Error getting conversations for user {user_id}: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def get_conversation_messages(conversation_id: str, user_id: str) -> List[Dict]:
        """获取会话的所有消息"""
        try:
            async with AsyncSessionLocal() as db:
                # 首先验证会话属于该用户
                stmt = select(Conversation).where(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()
                
                if not conversation:
                    raise ValueError(f"Conversation {conversation_id} not found or not owned by user {user_id}")
                
                # 查询会话的所有消息
                stmt = select(Message).where(
                    Message.conversation_id == conversation_id
                ).order_by(Message.created_at)
                result = await db.execute(stmt)
                messages = result.scalars().all()
                return [
                    {
                        "id": msg.id,
                        "sender": msg.sender,
                        "content": msg.content,
                        "parts": msg.parts,
                        "created_at": msg.created_at.isoformat(),
                        "message_type": msg.message_type
                    }
                    for msg in messages
                ]
                
        except Exception as e:
            log.error(f"Error getting messages for conversation {conversation_id}: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def delete_conversation(conversation_id: str):
        """删除会话及其所有消息"""
        try:
            async with AsyncSessionLocal() as db:
                # 查询会话
                stmt = select(Conversation).where(Conversation.id == conversation_id)
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()
                
                if not conversation:
                    raise ValueError(f"Conversation {conversation_id} not found")
                
                # 删除会话(会自动级联删除相关消息)
                await db.delete(conversation)
                await db.commit()
                
                log.info(f"已删除会话 {conversation_id} 及其所有消息")
        except Exception as e:
            log.error(f"删除会话失败: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def update_conversation_name(conversation_id: str, name: str):
        try:
            async with AsyncSessionLocal() as db:
                stmt = (
                    update(Conversation)
                    .where(Conversation.id == conversation_id)
                    .values(title=name)
                )
                await db.execute(stmt)
                await db.commit()
                log.info(f"已更新会话 {conversation_id} 的名称为 {name}")
        except Exception as e:
            log.error(f"更新会话名称失败: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def get_conversation_by_id(conversation_id: str, user_id: str) -> Dict:
        """根据ID获取单个会话"""
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(Conversation).where(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id
                )
                result = await db.execute(stmt)
                conversation = result.scalar_one_or_none()

                if not conversation:
                    raise ValueError(f"Conversation {conversation_id} not found or not owned by user {user_id}")

                return {
                    "id": conversation.id,
                    "title": conversation.title,
                    "created_at": conversation.created_at.isoformat(),
                    "status": conversation.status,
                    "dialogue_type": conversation.dialogue_type.value
                }

        except Exception as e:
            log.error(f"Error getting conversation {conversation_id}: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def get_last_assistant_message(conversation_id: str) -> Optional[Message]:
        async with AsyncSessionLocal() as db:
            stmt = select(Message).where(
                Message.conversation_id == conversation_id,
                Message.sender == "assistant"
            ).order_by(Message.created_at.desc()).limit(1)
            result = await db.execute(stmt)
            return result.scalar_one_or_none()

    @staticmethod
    async def update_message_parts(message_id: str, parts: list):
        async with AsyncSessionLocal() as db:
            stmt = update(Message).where(Message.id == message_id).values(parts=parts)
            await db.execute(stmt)
            await db.commit()

    @staticmethod
    async def get_llm_context(conversation_id: str) -> List[Dict]:
        """获取用于 LLM 上下文重建的消息列表（纯文本，过滤空内容）"""
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(Message).where(
                    Message.conversation_id == conversation_id,
                    Message.content.isnot(None),
                    Message.content != "",
                ).order_by(Message.created_at)
                result = await db.execute(stmt)
                messages = result.scalars().all()
                return [
                    {
                        "role": "user" if msg.sender == "user" else "assistant",
                        "content": msg.content,
                    }
                    for msg in messages
                ]
        except Exception as e:
            log.error(f"Error getting LLM context for conversation {conversation_id}: {str(e)}", exc_info=True)
            raise

    @staticmethod
    async def get_llm_messages(conversation_id: str) -> List[Dict]:
        """获取用于 LLM 上下文重建的消息列表（纯文本，过滤空内容）"""
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(Message).where(
                    Message.conversation_id == conversation_id,
                    Message.content.isnot(None),
                    Message.content != "",
                ).order_by(Message.created_at)
                result = await db.execute(stmt)
                messages = result.scalars().all()
                return [
                    {
                        "role": "user" if msg.sender == "user" else "assistant",
                        "content": msg.content,
                        "parts": msg.parts
                    }
                    for msg in messages
                ]
        except Exception as e:
            log.error(f"Error getting LLM context for conversation {conversation_id}: {str(e)}", exc_info=True)
            raise