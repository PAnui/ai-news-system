"""AI 问答路由：RAG 检索增强 + DeepSeek 流式输出"""
import os
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
import httpx

from config.db_conf import get_db
from crud import news as news_crud
from utils.auth import get_current_user
from models.users import User

router = APIRouter(prefix="/api/ai", tags=["ai"])

# DeepSeek API 配置（从环境变量读取）
DEEPSEEK_API_URL = os.getenv("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]


@router.post("/chat")
async def ai_chat(
    req: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. 取用户最后一条问题，从新闻库搜相关内容（RAG）
    user_question = req.messages[-1].content if req.messages else ""
    related = await news_crud.search_news_by_keyword(db, user_question, limit=3)

    # 2. 拼 system prompt
    system_content = "你是一个新闻助手，基于以下新闻资料回答用户问题。如果资料里没有相关内容，就用你自己的知识回答。\n\n"
    if related:
        system_content += "【参考新闻资料】\n"
        for i, n in enumerate(related, 1):
            system_content += f"{i}. {n.title}\n   {n.description}\n\n"
    else:
        system_content += "（未找到相关新闻资料，请用你的知识回答）"

    # 3. 构造发给 DeepSeek 的消息
    api_messages = [{"role": "system", "content": system_content}]
    for m in req.messages:
        api_messages.append({"role": m.role, "content": m.content})

    # 4. 流式转发给 DeepSeek
    async def stream():
        async with httpx.AsyncClient(timeout=60.0) as client:
            headers = {
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": DEEPSEEK_MODEL,
                "messages": api_messages,
                "stream": True,
            }
            async with client.stream("POST", DEEPSEEK_API_URL, json=payload, headers=headers) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        yield f"{line}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")
