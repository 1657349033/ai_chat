import time
from backend.app.core.log_config import log
from typing import Optional

from daytona import (
    DaytonaConfig,
    Daytona,
    CreateSandboxFromSnapshotParams,
)

from backend.app.config.settings import settings

config = DaytonaConfig(
    api_key=settings.DAYTONA_API_KEY,
    api_url=settings.DAYTONA_API_URL,
)
client = Daytona(config)

# 标准工作区子目录
STANDARD_SUBDIRS = ("input", "work", "output", ".venv")


class SandboxManager:
    def __init__(self, daytona_client: Daytona):
        self.client = daytona_client

    # ---------- 内部工具 ----------

    def _wait_ready(self, sandbox, timeout: int = 60) -> None:
        """轮询直到沙箱可执行命令"""
        deadline = time.time() + timeout
        last_err: Optional[Exception] = None
        while time.time() < deadline:
            try:
                r = sandbox.process.exec("echo ready")
                if r.exit_code == 0 and "ready" in (r.result or ""):
                    return
            except Exception as e:
                last_err = e
            time.sleep(1)
        raise RuntimeError(f"sandbox not ready within {timeout}s: {last_err}")

    def _ensure_running(self, sandbox) -> None:
        """如果沙箱处于停止/归档状态则启动"""
        state = getattr(sandbox, "state", None) or getattr(sandbox, "status", None)
        if state and str(state).lower() in {"stopped", "archived"}:
            try:
                sandbox.start()
                log.info(f"sandbox {getattr(sandbox, 'id', '?')} started")
            except Exception as e:
                log.warning(f"sandbox start raised (可能已在启动中): {e}")

    def _ensure_workspace(self, sandbox, work_dir: str) -> None:
        """幂等地创建 work_dir 及其 4 个标准子目录"""
        paths = " ".join(f"'{work_dir}/{d}'" for d in STANDARD_SUBDIRS)
        cmd = f"mkdir -p '{work_dir}' {paths}"
        r = sandbox.process.exec(cmd)
        if r.exit_code != 0:
            raise RuntimeError(
                f"failed to prepare workspace at {work_dir}: {r.result}"
            )

    # ---------- 对外接口 ----------

    def get_or_create_sandbox(self, user_id: str, work_dir: str):
        """
        获取（或创建）用户的沙箱，确保已启动且工作目录就绪。

        :param user_id:  用户 ID，用作 Daytona label 检索
        :param work_dir: AI 在沙箱内的工作根目录，
                         自动确保 input/ work/ output/ .venv/ 存在
        :return: 已就绪的 sandbox 对象
        """
        sandbox = None

        # 1) 找已有的
        try:
            result = self.client.list(labels={"user_id": user_id})
            if result.items:
                sandbox = result.items[0]
                log.info(f"found existing sandbox for user_id={user_id}")
        except Exception as e:
            log.warning(f"list sandbox failed for user_id={user_id}: {e}")

        # 2) 没有就创建
        if sandbox is None:
            params = CreateSandboxFromSnapshotParams(
                labels={"user_id": user_id},
                auto_stop_interval=1800,
                auto_delete_interval=3600,
            )
            sandbox = self.client.create(params)
            log.info(f"created new sandbox for user_id={user_id}")

        # 3) 必要时启动
        self._ensure_running(sandbox)

        # 4) 等就绪
        self._wait_ready(sandbox)

        # 5) 建工作目录
        self._ensure_workspace(sandbox, work_dir)

        return sandbox


sandbox_mgr = SandboxManager(client)