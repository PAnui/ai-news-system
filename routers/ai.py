"""AI 问答路由：RAG 检索增强 + DeepSeek 流式输出"""
import json
import os
import re
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
import httpx

from config.db_conf import get_db
from crud import news as news_crud
from utils import vector_store
from utils import rerank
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


# ============ RAG 检索策略 ============

# 与打标签脚本一致的商品词表，作为一级检索维度
VOCAB = ["政策", "经济", "科技", "民生", "国际", "军事",
         "教育", "医疗", "文化", "体育", "环保", "交通"]

# 问题里的口语词 → 标签，补充词表命中
TAG_HINT = {
    "AI": "科技", "人工智能": "科技", "芯片": "科技", "航天": "科技",
    "量子": "科技", "大模型": "科技", "股市": "经济", "金融": "经济",
    "GDP": "经济", "外贸": "经济", "两会": "政策", "国务院": "政策",
    "改革": "政策", "规划": "政策", "房价": "民生", "养老": "民生",
    "就业": "民生", "医保": "医疗", "医院": "医疗", "高考": "教育",
    "学校": "教育", "足球": "体育", "奥运": "体育", "污染": "环保",
    "气候": "环保", "高铁": "交通", "春运": "交通", "外交": "国际",
    "军队": "军事", "电影": "文化", "音乐": "文化",
}

# 提问用语，切词前先剔除
STOP_WORDS = [
    "最近", "最新", "有什么", "有哪些", "怎么样", "如何", "什么", "哪些",
    "新闻", "消息", "资讯", "情况", "进展", "动态", "请问", "帮我",
    "介绍", "说说", "看看", "一下", "相关", "关于", "现在", "今天",
    "的", "了", "吗", "呢", "呀", "啊", "吧", "和", "与", "在", "是",
    "有", "我", "你", "他", "她", "它", "这", "那", "能", "会", "可以",
]


def extract_tags(question: str) -> list[str]:
    """从问题里抽取标签：先匹配具体词，再匹配固定词表"""
    tags = []
    for word in sorted(TAG_HINT, key=len, reverse=True):
        if word in question and TAG_HINT[word] not in tags:
            tags.append(TAG_HINT[word])
    for t in VOCAB:
        if t in question and t not in tags:
            tags.append(t)
    return tags[:3]


def extract_keywords(question: str, tags: list[str]) -> list[str]:
    """切出可用于 LIKE 的关键词：去标点、去提问用语"""
    text = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", " ", question)
    for w in sorted(STOP_WORDS, key=len, reverse=True):
        text = text.replace(w, " ")
    words = []
    for w in text.split():
        if len(w) >= 2 and w not in tags and w not in words:
            words.append(w)
    return words[:6]


async def retrieve(db, question: str):
    """多路召回：向量 → 重排 → 关键词 → 标签 → 最新新闻兜底"""
    tags = extract_tags(question)
    words = extract_keywords(question, tags)
    results, seen = [], set()

    # 0. 向量召回（语义匹配，能认出「电动车=新能源汽车」这类同义说法）
    #    先取 10 条候选，再交给 rerank 精排，避免 top4 里混进「看着像」的噪音
    vec_hits = await vector_store.search_similar(db, question, top_k=10)
    if vec_hits:
        candidates = await news_crud.get_news_by_ids(db, [news_id for news_id, _ in vec_hits])
        docs = [(n.id, f"{n.title}。{n.description or ''}。标签：{n.tags or ''}") for n in candidates]
        ranked = await rerank.rerank(question, docs, top_n=4)

        if ranked:
            by_id = {n.id: n for n in candidates}
            for news_id, _ in ranked:
                n = by_id.get(news_id)
                if n and n.id not in seen:
                    seen.add(n.id)
                    results.append(n)
            print(f"[RERANK] 候选 {len(docs)} 条 → 重排后 {len(results)} 条，"
                  f"分数 {[round(s, 3) for _, s in ranked]}")
        else:
            for n in candidates[:4]:
                if n.id not in seen:
                    seen.add(n.id)
                    results.append(n)
            print(f"[VEC] 命中 {len(results)} 条（未重排），相似度 "
                  f"{[round(s, 3) for _, s in vec_hits[:4]]}")

    # 1. 关键词召回补足（精确，能压住泛标签的噪音）
    if len(results) < 4 and words:
        for n in await news_crud.search_news_by_keywords(db, words, limit=4):
            if n.id not in seen:
                seen.add(n.id)
                results.append(n)

    # 2. 标签召回补足
    for t in tags:
        if len(results) >= 4:
            break
        for n in await news_crud.search_news_by_tag(db, t, limit=4):
            if n.id not in seen:
                seen.add(n.id)
                results.append(n)

    # 3. 兜底：仍然没有命中，用最新新闻，避免模型完全无上下文
    if not results:
        results = await news_crud.get_latest_news(db, limit=3)

    results = results[:4]
    print(f"[RAG] 问题={question!r} 标签={tags} 关键词={words} 召回={len(results)}条")
    return results, tags, words


@router.post("/chat")
async def ai_chat(
    req: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. 取用户最后一条问题，检索相关新闻（RAG）
    user_question = req.messages[-1].content if req.messages else ""
    related, hit_tags, hit_words = await retrieve(db, user_question)

    # 2. 拼 system prompt
    system_content = (
        "你是一个新闻助手。请优先基于下面提供的【参考新闻资料】回答用户问题。"
        "引用资料时用方括号标注序号，例如 [1]、[2]；"
        "不要在回答末尾重复罗列来源清单，系统会自动在下方展示。"
        "如果资料确实无法回答，再补充你自己的知识，并说明这一点。\n\n"
    )
    if related:
        system_content += "【参考新闻资料】\n"
        for i, n in enumerate(related, 1):
            system_content += (
                f"{i}. 标题：{n.title}\n"
                f"   标签：{n.tags or '无'}\n"
                f"   摘要：{n.description or ''}\n"
                f"   发布时间：{n.publish_time}\n\n"
            )
        if hit_tags:
            system_content += f"（本次按标签召回：{'、'.join(hit_tags)}）\n"
    else:
        system_content += "（未检索到相关新闻资料，请如实说明并用你的知识回答）"

    # 3. 构造发给 DeepSeek 的消息
    api_messages = [{"role": "system", "content": system_content}]
    for m in req.messages:
        api_messages.append({"role": m.role, "content": m.content})

    # 4. 流式转发给 DeepSeek
    async def stream():
        # 先把命中的新闻推给前端，用户能在回答上方看到「答案是从哪几条来的」
        if related:
            refs = [
                {
                    "id": n.id,
                    "title": n.title,
                    "image": n.image or "",
                    "tags": n.tags or "",
                    "publishTime": n.publish_time.strftime("%Y-%m-%d") if n.publish_time else "",
                }
                for n in related
            ]
            yield f"data: {json.dumps({'type': 'references', 'data': refs}, ensure_ascii=False)}\n\n"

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
