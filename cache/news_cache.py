"""新闻模块 Redis 缓存（旁路缓存策略 Cache-Aside）"""
from config.cache_conf import get_json_cache, set_cache

# 缓存 key
CACHE_KEY_CATEGORIES = "news:categories"


# 读：从缓存取新闻分类列表
async def get_cached_categories():
    return await get_json_cache(CACHE_KEY_CATEGORIES)


# 写：把新闻分类列表存进缓存，过期 1 小时
async def set_cache_categories(categories):
    await set_cache(CACHE_KEY_CATEGORIES, categories, expire=3600)


# ============ 新闻列表缓存 ============

# 读：从缓存取指定分类的新闻列表
async def get_cached_news_list(category_id: int, skip: int, limit: int):
    key = f"news:list:{category_id}:{skip}:{limit}"
    return await get_json_cache(key)


# 写：把新闻列表存进缓存，过期 5 分钟
async def set_cache_news_list(category_id: int, skip: int, limit: int, news_list):
    key = f"news:list:{category_id}:{skip}:{limit}"
    await set_cache(key, news_list, expire=300)
