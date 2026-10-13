from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud import favorite as fav_crud
from models.users import User
from utils.auth import get_current_user
from utils.response import success_response

router = APIRouter(prefix="/api/favorite", tags=["favorite"])


class FavoriteAdd(BaseModel):
    newsId: int


@router.get("/check")
async def check_favorite_status(
    newsId: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """检查当前用户是否收藏了某条新闻"""
    fav = await fav_crud.get_favorite(db, current_user.id, newsId)
    return success_response(data={"isFavorite": fav is not None})


@router.post("/add")
async def add_favorite(
    data: FavoriteAdd,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """添加收藏（已收藏则不重复添加）"""
    existing = await fav_crud.get_favorite(db, current_user.id, data.newsId)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="已经收藏过了")
    await fav_crud.add_favorite(db, current_user.id, data.newsId)
    return success_response(message="收藏成功")


@router.delete("/remove")
async def cancel_favorite(
    newsId: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """取消收藏"""
    ok = await fav_crud.remove_favorite(db, current_user.id, newsId)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未收藏该新闻")
    return success_response(message="已取消收藏")


@router.get("/list")
async def favorite_list(
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取当前用户的收藏列表（含新闻标题/封面）"""
    offset = (page - 1) * page_size
    rows = await fav_crud.get_user_favorites(db, current_user.id, offset, page_size)
    total = await fav_crud.count_user_favorites(db, current_user.id)
    return success_response(data={
        "list": [
            {
                "favoriteId": fav.id,
                "newsId": news.id,
                "title": news.title,
                "image": news.image,
                "author": news.author,
                "views": news.views,
                "favoriteTime": fav.created_at
            }
            for fav, news in rows
        ],
        "total": total
    })


@router.delete("/clear")
async def clear_favorites(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """清空当前用户所有收藏"""
    count = await fav_crud.clear_user_favorites(db, current_user.id)
    return success_response(data={"deleted": count}, message="已清空收藏")
