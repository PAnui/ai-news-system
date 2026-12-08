from fastapi import APIRouter, Depends, Query, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from config.db_conf import get_db
from config.cache_conf import get_cache, set_cache
from crud import news

# tags 分组 标签
router = APIRouter(prefix="/api/news", tags=["news"])

# 接口实现流程
# 1. 模块化路由 → API 接口规范文档
# 2. 定义模型类 → 数据库表(数据库设计文档)
# 3. 在 crud 文件夹里面创建文件，封装操作数据库的方法
# 4. 在路由处理函数里面调用 crud 封装好的方法，响应结果


@router.get("/categories")
async def get_categories(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    # 先获取数据库里面新闻分类数据 → 先定义模型类 → 封装查询数据的方法
    categories = await news.get_categories(db, skip, limit)
    return {
        "code": 200,
        "message": "获取新闻分类成功",
        "data": categories
    }


@router.get("/list")
async def get_news_list(
    category_id: int = Query(default=..., alias="categoryId"),
    page: int = 1,
    page_size: int = Query(default=10, alias="pageSize", le=100),
    db: AsyncSession = Depends(get_db)
):
    # 思路: 处理分页规则 → 查询新闻列表 → 计算总量 → 计算是否还有更多
    offset = (page - 1) * page_size
    news_list = await news.get_news_list(db, category_id, offset, page_size)
    total = await news.get_news_count(db, category_id)
    # (跳过的 + 当前列表里面的数量) < 总量
    has_more = (offset + len(news_list)) < total
    return {
        "code": 200,
        "message": "获取新闻列表成功",
        "data": {
            "list": news_list,
            "total": total,
            "hasMore": has_more
        }
    }


@router.get("/detail")
async def get_news_detail(
    request: Request,
    news_id: int = Query(default=..., alias="id"),
    db: AsyncSession = Depends(get_db)
):
    # 获取新闻详情 + 浏览量+1 + 相关新闻
    news_detail = await news.get_news_detail(db, news_id)
    if not news_detail:
        raise HTTPException(status_code=404, detail="新闻不存在")

    # 浏览量累加：同一 IP 30 分钟内多次刷新只算一次，避免刷量
    client_ip = request.client.host if request.client else "unknown"
    view_key = f"news:viewed:{news_detail.id}:{client_ip}"
    if not await get_cache(view_key):
        await news.increase_news_views(db, news_detail.id)
        await set_cache(view_key, "1", expire=1800)
        news_detail.views += 1

    # 相关推荐：同分类的其他新闻
    related_news = await news.get_related_news(db, news_detail.category_id, news_detail.id)
    return {
        "code": 200,
        "message": "success",
        "data": {
            "id": news_detail.id,
            "title": news_detail.title,
            "content": news_detail.content,
            "image": news_detail.image,
            "author": news_detail.author,
            "publishTime": news_detail.publish_time,
            "categoryId": news_detail.category_id,
            "views": news_detail.views,
            "tags": news_detail.tags or "",
            "relatedNews": [
                {
                    "id": item.id,
                    "title": item.title,
                    "image": item.image,
                    "views": item.views,
                    "publishTime": item.publish_time
                }
                for item in related_news
            ]
        }
    }


@router.get("/search")
async def search_news(
    keyword: str = Query(default="", description="搜索关键词，按标题匹配"),
    page: int = 1,
    page_size: int = Query(default=10, alias="pageSize", le=50),
    db: AsyncSession = Depends(get_db)
):
    """站内搜索：标题优先，摘要兜底"""
    kw = keyword.strip()
    if not kw:
        return {
            "code": 200,
            "message": "关键词为空",
            "data": {"list": [], "keyword": "", "total": 0, "hasMore": False}
        }

    offset = (page - 1) * page_size
    news_list = await news.search_news(db, kw, offset, page_size)
    total = await news.search_news_count(db, kw)
    has_more = (offset + len(news_list)) < total
    return {
        "code": 200,
        "message": "success",
        "data": {
            "list": news_list,
            "keyword": kw,
            "total": total,
            "hasMore": has_more
        }
    }


@router.get("/by_tag")
async def get_news_by_tag(
    tag: str = Query(...),
    page: int = 1,
    page_size: int = Query(default=10, alias="pageSize", le=100),
    db: AsyncSession = Depends(get_db)
):
    """按标签筛选新闻"""
    offset = (page - 1) * page_size
    news_list = await news.get_news_by_tag(db, tag, offset, page_size)
    total = await news.get_news_count_by_tag(db, tag)
    has_more = (offset + len(news_list)) < total
    return {
        "code": 200,
        "message": "success",
        "data": {
            "list": news_list,
            "tag": tag,
            "total": total,
            "hasMore": has_more
        }
    }
