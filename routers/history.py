from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, AliasChoices
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud import history as hist_crud
from models.users import User
from utils.auth import get_current_user
from utils.response import success_response

router = APIRouter(prefix="/api/history", tags=["history"])


class HistoryAdd(BaseModel):
    # 兼容前端 camelCase 与后端 snake_case 两种写法
    news_id: int = Field(validation_alias=AliasChoices("news_id", "newsId"))


@router.post("/add")
async def add_history(
    data: HistoryAdd,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """添加一条浏览历史（浏览新闻详情时调用）"""
    await hist_crud.add_history(db, current_user.id, data.news_id)
    return success_response(message="已记录浏览历史")


@router.get("/list")
async def history_list(
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取浏览历史列表（含新闻信息，按浏览时间倒序）"""
    offset = (page - 1) * page_size
    rows = await hist_crud.get_user_history(db, current_user.id, offset, page_size)
    total = await hist_crud.count_user_history(db, current_user.id)
    return success_response(data={
        "list": [
            {
                "historyId": h.id,
                "newsId": news.id,
                "title": news.title,
                "image": news.image,
                "author": news.author,
                "views": news.views,
                "viewTime": h.view_time
            }
            for h, news in rows
        ],
        "total": total
    })


@router.delete("/cancel")
async def cancel_history(
    history_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除单条浏览记录"""
    ok = await hist_crud.remove_history(db, history_id, current_user.id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记录不存在")
    return success_response(message="已删除")


@router.delete("/clear")
async def clear_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """清空浏览历史"""
    count = await hist_crud.clear_user_history(db, current_user.id)
    return success_response(data={"deleted": count}, message="已清空浏览历史")
