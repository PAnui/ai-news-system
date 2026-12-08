"""向量接口自检：确认 key、模型、维度、耗时都能通，不打印 key 本身"""
import os
import time

import httpx
from dotenv import load_dotenv

load_dotenv()

KEY = os.getenv("DASHSCOPE_API_KEY", "").strip()
if not KEY:
    raise SystemExit("未读到 DASHSCOPE_API_KEY，检查 .env")

print(f"key 已读取：长度 {len(KEY)}，前缀 {KEY[:3]}***")

URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/embeddings"
payload = {
    "model": "text-embedding-v3",
    "input": ["新能源汽车渗透率突破35%", "电动车在中国卖得怎么样"],
    "dimensions": 1024,
    "encoding_format": "float",
}

t0 = time.time()
try:
    r = httpx.post(URL, headers={"Authorization": f"Bearer {KEY}"}, json=payload, timeout=40)
except Exception as e:
    raise SystemExit(f"网络请求失败：{e}")

cost = time.time() - t0
if r.status_code != 200:
    print(f"HTTP {r.status_code}")
    print(r.text[:500])
    raise SystemExit("接口返回异常，检查是否已关闭「额度用尽即停」")

data = r.json()["data"]
dim = len(data[0]["embedding"])
print(f"状态码 {r.status_code}，返回 {len(data)} 条，维度 {dim}，耗时 {cost:.2f}s")

# 顺手验证语义相似度：两句话意思接近，余弦应该明显偏高
v1, v2 = data[0]["embedding"], data[1]["embedding"]
dot = sum(a * b for a, b in zip(v1, v2))
n1 = sum(a * a for a in v1) ** 0.5
n2 = sum(b * b for b in v2) ** 0.5
print(f"「新能源汽车」与「电动车」余弦相似度：{dot / (n1 * n2):.4f}")

usage = r.json().get("usage", {})
print(f"本次消耗 token：{usage.get('total_tokens', '未知')}")