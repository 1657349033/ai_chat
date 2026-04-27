from deepagents import create_deep_agent
from langchain_daytona import DaytonaSandbox
from langgraph.checkpoint.memory import MemorySaver
from backend.app.ai.agents.llm.chat_client import chat_model_client
from backend.app.ai.agents.lead_agent.prompt import build_sandbox_prompt
from backend.app.ai.agents.sandbox.sandbox_client import sandbox_mgr

checkpointer = MemorySaver()

async  def get_lead_agent(user_id:str,session_id:str):
    work_dir = f"/tmp/daytona/{session_id}"
    sandbox = sandbox_mgr.get_or_create_sandbox(user_id, work_dir)
    backend = DaytonaSandbox(
            sandbox=sandbox,
            timeout=300,
            sync_polling_interval=0.25,
        )
    system_prompt = build_sandbox_prompt(
        working_directory=work_dir,
        user_timezone="Asia/Shanghai",
        user_locale="zh-CN",
        python_version="3.11.14",
        node_version="22.14.0",
    )
    agent = create_deep_agent(
        model=chat_model_client,
        backend=backend,
        checkpointer=checkpointer,
        system_prompt=system_prompt,
    )
    return agent