import asyncio
import json
import uuid
from datetime import timedelta, datetime

from fastapi import APIRouter, Depends, Body
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage, AIMessageChunk
from langgraph.types import Command
from starlette.responses import StreamingResponse

from backend.app.ai.agents.lead_agent.agent import get_lead_agent
from backend.app.ai.agents.tools.widget_tool import make_search_from_search
from backend.app.core.log_config import log
from backend.app.core.security import get_current_user
from backend.app.models.user import User
from backend.app.models.message import Message
from backend.app.schemas.chat import ChatRequest
from backend.app.services.conversation import ConversationService

chat_router = APIRouter()

# 最近 N 轮使用 parts 精确重建，超出部分用 content 摘要
RECENT_TURNS = 5


# ── 辅助函数 ─────────────────────────────────────────────────

def _sse(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


def _build_messages_from_parts(turn: dict) -> list:
    """
    从一条 assistant 记录的 parts 还原完整消息链：
      AIMessage(content, tool_calls) + ToolMessage * N
    """
    parts = turn.get("parts") or []
    tool_calls = [p for p in parts if p["type"] == "tool_call"]
    tool_results = {p["id"]: p for p in parts if p["type"] == "tool_result"}
    text_content = turn.get("content") or ""

    messages = []

    if tool_calls:
        # 还原 AIMessage with tool_calls
        messages.append(AIMessage(
            content=text_content  or None,
            additional_kwargs={
                "tool_calls": [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": json.dumps(tc["args"], ensure_ascii=False),
                        },
                    }
                    for tc in tool_calls
                ]
            },
        ))
        # 紧跟每个 ToolMessage（LLM 协议要求 tool_call 和 tool_result 必须成对）
        for tc in tool_calls:
            result = tool_results.get(tc["id"])
            messages.append(ToolMessage(
                content=result.get("content", "") if result else "",
                name=tc["name"],
                tool_call_id=tc["id"],
            ))
    else:
        messages.append(AIMessage(content=text_content))

    return messages


async def _restore_memory_if_needed(graph,thread_config: dict, conversation_id: str):
    """
    服务重启后，若 MemorySaver 中无数据，从数据库重建历史上下文：
    - 最近 RECENT_TURNS 轮：从 parts 精确还原（含 tool_call / tool_result）
    - 更早的轮次：用 content 文本摘要折叠成一条 SystemMessage
    """
    try:
        state_snapshot = graph.get_state(thread_config)
        if state_snapshot and state_snapshot.values.get("messages"):
            return  # MemorySaver 有数据，无需恢复

        # get_llm_context 按时间正序返回 [{role, content, parts}]
        history = await ConversationService.get_llm_messages(conversation_id)
        if not history:
            return

        # 按轮次分组（user + assistant 为一轮）
        turns: list[list[dict]] = []
        current: list[dict] = []
        for msg in history:
            current.append(msg)
            if msg["role"] == "assistant":
                turns.append(current)
                current = []

        recent_turns = turns[-RECENT_TURNS:]
        old_turns = turns[:-RECENT_TURNS]

        messages = []

        # 早期轮次 → 折叠成摘要 SystemMessage
        if old_turns:
            summary_lines = []
            for turn in old_turns:
                for msg in turn:
                    if msg["role"] == "user":
                        summary_lines.append(f"用户: {msg['content']}")
                    elif msg["role"] == "assistant" and msg.get("content"):
                        summary_lines.append(f"助手: {msg['content']}")
            summary = "\n".join(summary_lines)
            messages.append(SystemMessage(
                content=f"以下是早期对话摘要，供参考：\n{summary}"
            ))

        # 最近 N 轮 → 从 parts 精确还原
        for turn in recent_turns:
            for msg in turn:
                if msg["role"] == "user":
                    messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    messages.extend(_build_messages_from_parts(msg))

        if messages:
            # 调试：打印每条消息的类型和 content
            for i, m in enumerate(messages):
                log.info(f"[restore] [{i}] {type(m).__name__} content={repr(m.content)[:100]}")
            await graph.aupdate_state(thread_config, {"messages": messages})
            log.info(
                f"✅ 上下文恢复完成：摘要 {len(old_turns)} 轮 + 精确 {len(recent_turns)} 轮，"
                f"共 {len(messages)} 条消息"
            )

    except Exception as e:
        log.warning(f"恢复历史上下文失败: {e}")


async def _check_pending_state(graph,thread_config: dict) -> bool:
    try:
        state = graph.get_state(thread_config)
        if not state:
            return False
        has_interrupt = any(bool(t.interrupts) for t in (state.tasks or []))
        if has_interrupt:
            return True
        if state.next:
            log.warning("图有未完成节点但无中断，清除残留状态")
            await graph.aupdate_state(thread_config, state.values)
    except Exception as e:
        log.warning(f"获取状态失败: {e}")
    return False


async def _handle_interrupt_resume(conversation_id: str, query: str):
    """恢复中断：回写上一条 assistant 消息的 interruption selected 字段"""
    last_msg = await ConversationService.get_last_assistant_message(conversation_id)
    if last_msg and last_msg.parts:
        parts = last_msg.parts
        for part in parts:
            if part.get("type") == "interruption":
                part["data"]["selected"] = query
                break
        await ConversationService.update_message_parts(last_msg.id, parts)


async def _save_round(
    conversation_id: str,
    query: str,
    save_content: str,
    collected_parts: list,
    is_resuming: bool,
):
    if is_resuming:
        await _handle_interrupt_resume(conversation_id, query)

    user_message = Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation_id,
        content=query,
        sender="user",
        message_type="text",
        created_at=datetime.now() - timedelta(seconds=1),
    )

    if save_content or collected_parts:
        assistant_message = Message(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            content=save_content,   # 纯文本，LLM 上下文重建用
            parts=collected_parts,  # 完整 parts，前端渲染用
            sender="assistant",
        )
        await ConversationService.save_messages(messages=[user_message, assistant_message])
    else:
        await ConversationService.save_messages(messages=[user_message])


# ── 流式事件生成器 ───────────────────────────────────────────

async def _run_stream(
    graph,
    stream_input,
    thread_config: dict,
    request: ChatRequest,
    is_resuming: bool,
):
    # 流式 tool_call 累积缓冲: index -> {name, args, id}
    tool_buf = {}

    # 存储用
    collected_parts: list = []
    text_parts: list[str] = []  # 收集纯文本，最终拼成 content 喂 LLM

    def _parse_args(raw_args):
        if not raw_args:
            return {}
        if not isinstance(raw_args, str):
            return raw_args
        try:
            return json.loads(raw_args)
        except (json.JSONDecodeError, TypeError):
            return {"raw": raw_args}

    def _emit_tool(name: str, args, tool_id: str):
        """推送 tool_call 事件并记录到 parts"""
        ev = {"type": "tool_call", "name": name, "args": args, "id": tool_id}
        collected_parts.append(ev)
        return _sse(ev)

    def _flush_tool(idx):
        if idx not in tool_buf:
            return []
        buf = tool_buf.pop(idx)
        return [_emit_tool(buf["name"], _parse_args(buf["args"]), buf["id"])]

    def _flush_all_tools():
        events = []
        for idx in list(tool_buf):
            events.extend(_flush_tool(idx))
        return events

    try:
        async for _, stream_type, data in graph.astream(
            input=stream_input,
            stream_mode=["messages"],
            config=thread_config,
            subgraphs=True,
        ):
            if stream_type != "messages":
                continue

            chunk, metadata = data
            # if isinstance(chunk, AIMessageChunk):
            #     log.info(f"[chunk] content={repr(chunk.content)[:80]} "
            #               f"kwargs={list(chunk.additional_kwargs.keys())} "
            #               f"attrs={[a for a in dir(chunk) if 'reason' in a.lower() or 'think' in a.lower()]}")
            if (
                not chunk.content
                and not getattr(chunk, "reasoning_content", None)
                and not chunk.additional_kwargs.get("reasoning_content")
                and not chunk.additional_kwargs.get("tool_calls")
                and not getattr(chunk, "tool_call_chunks", None)
                and not isinstance(chunk, ToolMessage)
            ):
                continue

            if {"no_stream"} & set(metadata.get("tags", [])):
                continue

            # ── 推理/思考 ────────────────────────────────────
            reasoning = (
                getattr(chunk, "reasoning_content", None)
                or chunk.additional_kwargs.get("reasoning_content")
            )
            if reasoning:
                # 合并连续 thinking chunk，避免碎片
                if collected_parts and collected_parts[-1]["type"] == "thinking":
                    collected_parts[-1]["data"] += reasoning
                else:
                    collected_parts.append({"type": "thinking", "data": reasoning})
                yield _sse({"type": "thinking", "data": reasoning})
                continue

            # ── 工具调用（非流式）────────────────────────────
            tool_calls = chunk.additional_kwargs.get("tool_calls", [])
            if tool_calls:
                for tc in tool_calls:
                    name = tc.get("name")
                    if not name:
                        continue
                    yield _emit_tool(name, _parse_args(tc.get("args", {})), tc.get("id", ""))
                continue

            # ── 工具调用（流式分片）──────────────────────────
            tool_call_chunks_list = getattr(chunk, "tool_call_chunks", None) or []
            if tool_call_chunks_list:
                for tc in tool_call_chunks_list:
                    idx = tc.get("index", 0)
                    name = tc.get("name")
                    args_chunk = tc.get("args", "") or ""
                    tool_id = tc.get("id")
                    if name:
                        if idx in tool_buf and tool_buf[idx]["name"]:
                            for ev in _flush_tool(idx):
                                yield ev
                        tool_buf[idx] = {"name": name, "args": args_chunk, "id": tool_id}
                    elif idx in tool_buf:
                        tool_buf[idx]["args"] += args_chunk
                        if tool_id and not tool_buf[idx].get("id"):
                            tool_buf[idx]["id"] = tool_id
                continue

            # ── 工具执行结果 ─────────────────────────────────
            if isinstance(chunk, ToolMessage):
                for ev in _flush_all_tools():
                    yield ev
                # 统一格式存 parts，前端按 name 判断渲染方式
                result_ev = {
                    "type": "tool_result",
                    "name": chunk.name,
                    "id": chunk.tool_call_id,
                    "status": "error" if chunk.status == "error" else "done",
                    "content": chunk.content,  # 原始内容，上下文重建用
                }
                # 特定工具附加结构化数据，供前端渲染
                if chunk.name == "widget_tool":
                    try:
                        parsed = json.loads(chunk.content) if isinstance(chunk.content, str) else chunk.content
                    except (json.JSONDecodeError, TypeError):
                        parsed = chunk.content
                    result_ev["data"] = parsed
                elif chunk.name =="search":
                    result_ev["data"] = make_search_from_search(chunk.content)
                collected_parts.append(result_ev)
                yield _sse(result_ev)
                continue

            # ── 模型正文 ─────────────────────────────────────
            if chunk.content:
                text_parts.append(chunk.content)
                # 合并连续 text chunk，避免存成碎片
                if collected_parts and collected_parts[-1]["type"] == "text":
                    collected_parts[-1]["data"] += chunk.content
                else:
                    collected_parts.append({"type": "text", "data": chunk.content})
                yield _sse({"type": "text", "data": chunk.content})

        # ── 流结束：flush 剩余 tool_buf ──────────────────────
        for ev in _flush_all_tools():
            yield ev

        # ── 检测中断 ─────────────────────────────────────────
        final_state = graph.get_state(thread_config)
        if final_state and final_state.tasks:
            interrupts = [i for t in final_state.tasks for i in t.interrupts]
            if interrupts:
                interrupt_ev = {
                    "type": "interruption",
                    "conversation_id": request.conversation_id,
                    "data": interrupts[0].value,
                }
                collected_parts.append({"type": "interruption", "data": interrupts[0].value})
                log.info(f"检测到中断: {interrupts[0].value}")
                yield _sse(interrupt_ev)

    except asyncio.CancelledError:
        log.info("客户端断开连接")
    except Exception as e:
        log.error(f"流处理异常: {e}", exc_info=True)
        yield _sse({"type": "error", "message": str(e)})
    finally:
        # ── 统一存库 ─────────────────────────────────────────
        save_content = "".join(text_parts)  # 只有正文文本，tool 内容不进 LLM 上下文
        await _save_round(
            conversation_id=request.conversation_id,
            query=request.query,
            save_content=save_content,
            collected_parts=collected_parts,
            is_resuming=is_resuming,
        )


# ── 路由 ─────────────────────────────────────────────────────

@chat_router.post("/")
async def chat(
    current_user: User = Depends(get_current_user),
    request: ChatRequest = Body(...),
):
    if not request.conversation_id:
        conversation = await ConversationService.create_conversation(current_user.id)
        request.conversation_id = conversation.id
        await ConversationService.update_conversation_name(request.conversation_id,  request.query[:50].replace('\n', ' ').strip())
    else:
        data = await ConversationService.get_conversation_by_id(
            request.conversation_id, user_id=current_user.id
        )
        if data and data["title"] == "新会话":
            await ConversationService.update_conversation_name(request.conversation_id,  request.query[:50].replace('\n', ' ').strip())

    request.thread_id = request.conversation_id
    thread_config = {
        "configurable": {
            "thread_id": str(request.conversation_id),
            "user_id": current_user.id,
        }
    }
    graph = await get_lead_agent(user_id=current_user.id,session_id=str(request.conversation_id))
    # 服务重启后从数据库恢复上下文（MemorySaver 有数据时自动跳过）
    await _restore_memory_if_needed(graph,thread_config, request.conversation_id)

    is_resuming = await _check_pending_state(graph,thread_config)
    stream_input = (
        Command(resume=request.query)
        if is_resuming
        else {"messages": [HumanMessage(content=request.query)]}
    )

    response = StreamingResponse(
        _run_stream(graph,stream_input, thread_config, request, is_resuming),
        media_type="text/event-stream",
    )
    response.headers["X-Conversation-ID"] = str(request.conversation_id)
    return response