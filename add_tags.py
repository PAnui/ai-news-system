"""批量给新闻打 AI 标签

规则：
1. 每条新闻固定 3 个标签
2. 3 个标签语义不能重叠，同义/近义只能出现一个（如「AI」与「人工智能」只留一个）
3. 拿不准的统一归到固定词表，保证标签收敛、可用于前端筛选
4. 幂等：只处理 tags 为空的新闻
"""
import os
import pymysql
import httpx
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

DEEPSEEK_URL = os.getenv("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions")
DEEPSEEK_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
if not DEEPSEEK_KEY:
    raise SystemExit("未找到 DEEPSEEK_API_KEY，请先检查项目根目录的 .env")

# 固定词表：优先从这里选，保证标签收敛
VOCAB = ["政策", "经济", "科技", "民生", "国际", "军事",
         "教育", "医疗", "文化", "体育", "环保", "交通"]

# 同义归并表：左边任一写法都归到右边，杜绝同义标签并存
SYNONYM = {
    "AI": "科技", "人工智能": "科技", "大模型": "科技", "机器学习": "科技",
    "算法": "科技", "芯片": "科技", "半导体": "科技", "航天": "科技",
    "量子": "科技", "通信": "科技", "5G": "科技", "互联网": "科技",
    "财经": "经济", "金融": "经济", "股市": "经济", "货币": "经济",
    "GDP": "经济", "贸易": "经济", "外贸": "经济", "消费": "经济",
    "政府": "政策", "国务院": "政策", "两会": "政策", "主席": "政策",
    "立法": "政策", "改革": "政策", "规划": "政策", "政务": "政策",
    "社会": "民生", "就业": "民生", "养老": "民生", "社保": "民生",
    "医保": "医疗", "健康": "医疗", "医院": "医疗", "药品": "医疗",
    "学校": "教育", "高考": "教育", "高校": "教育", "学生": "教育",
    "环境": "环保", "生态": "环保", "污染": "环保", "气候": "环保",
    "铁路": "交通", "航空": "交通", "春运": "交通", "公路": "交通",
    "足球": "体育", "篮球": "体育", "奥运": "体育", "赛事": "体育",
    "艺术": "文化", "电影": "文化", "娱乐": "文化", "旅游": "文化",
    "国防": "军事", "军队": "军事", "外交": "国际", "海外": "国际",
    # 长尾词归并，避免同类标签并发
    "社会治理": "民生", "社区治理": "民生", "公益": "民生", "家风": "民生",
    "家庭关系": "民生", "安全": "民生",
    "影视": "文化", "喜剧": "文化", "选秀": "文化", "音乐": "文化",
    "行业": "经济", "商业": "经济", "利率政策": "经济", "产业": "经济",
}

# 分类兜底：模型输出的标签不足 3 个时，按所属分类补齐
CAT_DEFAULT = {
    "头条": ["政策", "民生", "经济"], "社会": ["民生", "政策", "文化"],
    "国内": ["政策", "民生", "经济"], "国际": ["国际", "政策", "经济"],
    "娱乐": ["文化", "民生", "国际"], "体育": ["体育", "民生", "文化"],
    "科技": ["科技", "经济", "政策"], "财经": ["经济", "政策", "民生"],
}

PROMPT = """给下面这条新闻打 3 个标签，要求：
1. 优先从固定词表中选：{vocab}
2. 固定词表覆盖不到时，才可以自拟 2-4 字的通用类别词
3. 3 个标签含义不能重复或近义（例如「AI」和「人工智能」只能出现一个，「经济」和「财经」只能出现一个）
4. 只输出标签，用英文逗号分隔，不要解释、不要序号

所属分类：{category}
标题：{title}
摘要：{desc}

示例输出：科技,经济,政策"""


def canonicalize(raw_tags, category):
    """归一化：同义合并 → 去重 → 补齐 3 个"""
    out = []
    for t in raw_tags:
        t = (t or "").strip().strip("，,、 。.")
        if not t or len(t) > 6:
            continue
        t = SYNONYM.get(t, t)
        # 不在固定词表内的自拟标签直接丢弃，保证标签收敛
        if t in VOCAB and t not in out:
            out.append(t)
    # 不足 3 个时按分类兜底
    for d in CAT_DEFAULT.get(category or "", ["民生", "政策", "经济"]):
        if len(out) >= 3:
            break
        if d not in out:
            out.append(d)
    return out[:3]


def tag_one(row):
    nid, title, desc, category = row
    prompt = PROMPT.format(vocab="、".join(VOCAB), category=category or "未分类",
                           title=title, desc=desc or "")
    for _ in range(2):  # 失败重试一次
        try:
            resp = httpx.post(
                DEEPSEEK_URL,
                headers={"Authorization": f"Bearer {DEEPSEEK_KEY}"},
                json={"model": DEEPSEEK_MODEL,
                      "messages": [{"role": "user", "content": prompt}],
                      "temperature": 0.2,
                      "max_tokens": 40},
                timeout=25.0,
            )
            content = resp.json()["choices"][0]["message"]["content"]
            raw = [x for x in content.replace("\n", ",").replace("，", ",").split(",")]
            tags = canonicalize(raw, category)
            if tags:
                return nid, tags, content.strip()
        except Exception as e:
            err = str(e)[:60]
    return nid, None, "FAILED"


def main():
    conn = pymysql.connect(host="localhost", user="root", password="root",
                           db="news_app", charset="utf8mb4")
    cur = conn.cursor()
    cur.execute("""SELECT n.id, n.title, n.description, c.name
                   FROM news n LEFT JOIN news_category c ON n.category_id = c.id
                   WHERE n.tags IS NULL OR n.tags = ''""")
    rows = cur.fetchall()
    print(f"待打标签: {len(rows)} 条", flush=True)
    if not rows:
        print("全部打完了")
        return

    done, failed = 0, []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for nid, tags, preview in pool.map(tag_one, rows):
            if tags:
                cur.execute("UPDATE news SET tags = %s WHERE id = %s",
                            (",".join(tags), nid))
                conn.commit()
                done += 1
                if done % 20 == 0:
                    print(f"进度 {done}/{len(rows)}  最新: [{nid}] {','.join(tags)}", flush=True)
            else:
                failed.append(nid)

    print(f"\n完成 {done} 条，失败 {len(failed)} 条")
    if failed:
        print("失败 id:", failed[:20])
        print("重新执行本脚本即可补打（幂等）")
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()