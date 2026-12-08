"""探测百炼 rerank 接口是否可用（不打印 key）"""
import os

import httpx
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("DASHSCOPE_API_KEY", "").strip()
print("key 长度", len(key))

MODELS = ["gte-rerank-v2", "qwen3-reranker-0.6b"]

payload_base = {
    "input": {
        "query": "电动车发展情况",
        "documents": [
            "中国新能源车出口创新高，比亚迪单月销量突破30万辆",
            "中国新能源汽车渗透率突破35%，充电桩建设加速",
            "世界杯预选赛国足客场战平对手",
            "央行宣布降准0.5个百分点",
        ],
    },
    "parameters": {"return_documents": False, "top_n": 4},
}

for m in MODELS:
    body = dict(payload_base, model=m)
    try:
        r = httpx.post(
            "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=body,
            timeout=30,
        )
        print(f"\n[{m}] HTTP {r.status_code}")
        print(r.text[:400])
    except Exception as e:
        print(f"\n[{m}] 异常 {e}")