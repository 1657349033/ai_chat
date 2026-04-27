import asyncio
import sys

from fastapi import FastAPI, HTTPException
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.endpoints.chat import chat_router
from backend.app.api.endpoints.auth import auth_router
from backend.app.api.endpoints.conversation import conversation_router
import logging
from backend.app.core.exception_handler import (
    validation_exception_handler,
    http_exception_handler,
    global_exception_handler,
)
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
app = FastAPI()
app.add_exception_handler(RequestValidationError, validation_exception_handler)

app.add_exception_handler(StarletteHTTPException, http_exception_handler)

app.add_exception_handler(Exception, global_exception_handler)
app.include_router(chat_router, prefix="/api/chat")
app.include_router(auth_router, prefix="/api/auth")
app.include_router(conversation_router, prefix="/api/conversation")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
