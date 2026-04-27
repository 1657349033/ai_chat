import os
from pathlib import Path
import asyncio
import uvicorn
from backend.app.core.log_config import log


def start_server():
    os.chdir(Path(__file__).parent)
    log.info("Starting server...")
    log.info(f"Working directory: {os.getcwd()}")

    config = uvicorn.Config(
        "main:app",
        host="0.0.0.0",
        port=8000,
        access_log=False,
        log_level="error",
        reload=False,
    )
    server = uvicorn.Server(config)
    asyncio.run(server.serve())
    log.info("服务启动完成")


if __name__ == "__main__":
    start_server()