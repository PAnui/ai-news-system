import json
from typing import Any

import redis.asyncio as redis

REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0

# 创建 Redis 的连接对象
redis_client = redis.Redis(
    host=REDIS_HOST,        # Redis 服务器的主机地址
    port=REDIS_PORT,       # Redis 端口
    db=REDIS_DB,           # Redis 数据库编号，0~15
    decode_responses=True,  # 是否将字节数据解码为字符串
    protocol=2             # Windows 版 Redis 5.0 不支持 RESP3，强制用 RESP2
)


# ============ 缓存读写封装 ============

# 读字符串缓存
async def get_cache(key: str):
    try:
        return await redis_client.get(key)
    except Exception as e:
        print(f"获取缓存失败：{e}")
        return None


# 读取：列表或字典
async def get_json_cache(key: str):
    try:
        data = await redis_client.get(key)
        if data:
            return json.loads(data)  # 序列化
        return None
    except Exception as e:
        print(f"获取 JSON 缓存失败：{e}")
        return None


# 设置缓存
# setex(key, expire, value)
async def set_cache(key: str, value: Any, expire: int = 3600):
    try:
        if isinstance(value, (dict, list)):
            # 转字符串再存
            value = json.dumps(value, ensure_ascii=False)  # 中文正常保存
        await redis_client.setex(key, expire, value)
        return True
    except Exception as e:
        print(f"设置缓存失败：{e}")
        return False


# 删除缓存
async def delete_cache(key: str):
    try:
        await redis_client.delete(key)
    except Exception as e:
        print(f"删除缓存失败：{e}")
