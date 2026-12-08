"""标签规则复核：修正明显错配的标签（例：演唱会/电影被打成「体育」）
用法：python review_tags.py          # 只预览
      python review_tags.py --apply  # 写库
"""
import asyncio
import sys

from sqlalchemy import select

from config.db_conf import AsyncSessionLocal
from models.news import News

VOCAB = ["政策", "经济", "科技", "民生", "国际", "军事",
         "教育", "医疗", "文化", "体育", "环保", "交通"]

# 强特征词：命中则标签必须包含对应类别
RULES = {
    "文化": ["演唱会", "电影", "专辑", "电视剧", "剧集", "影帝", "影后", "开拍",
             "定档", "杀青", "综艺", "音乐", "歌手", "演员", "票房", "戏曲", "展览",
             "艺术", "画展", "博物馆", "非遗", "选秀", "偶像", "练习生",
             "青春有你", "巡演", "演出", "晚会", "颁奖"],
    "体育": ["球", "夺冠", "世界杯", "奥运", "亚运", "冬奥", "联赛", "CBA", "NBA",
             "F1", "田径", "游泳", "滑雪", "拳击", "体操", "足球", "女排", "男足"],
    "科技": ["AI", "人工智能", "芯片", "量子", "卫星", "火箭", "5G", "超算",
             "机器人", "互联网", "航天", "望远镜", "大模型", "算法"],
    "经济": ["GDP", "CPI", "股价", "央行", "降准", "加息", "财报", "营收",
             "油价", "汇率", "投资", "市值", "销售额", "关税", "楼市"],
    "政策": ["两会", "国务院", "规划", "监管", "政策", "主席", "人大", "政协", "法规"],
    "医疗": ["医院", "医保", "疫苗", "药品", "医疗", "诊疗", "癌症"],
    "教育": ["学校", "高考", "考生", "大学", "老师", "学生", "培训"],
    "环保": ["污染", "碳排放", "碳中和", "生态", "清洁能源", "气候变化"],
    "交通": ["高铁", "春运", "航班", "地铁", "公路", "铁路", "航空", "机场"],
    "国际": ["联合国", "欧盟", "美国", "俄罗斯", "日本", "欧洲", "全球", "外交"],
}


# 不足 3 个标签时按分类补齐
CAT_DEFAULT = {
    1: ["政策", "民生", "国际"],
    2: ["民生", "文化", "教育"],
    3: ["政策", "经济", "国际"],
    4: ["国际", "政策", "经济"],
    5: ["文化", "民生", "经济"],
    6: ["体育", "文化", "民生"],
    7: ["科技", "经济", "民生"],
    8: ["经济", "政策", "国际"],
}


def normalize(tags: list[str], title: str, desc: str, category_id: int) -> list[str]:
    text = f"{title} {desc}"
    tags = [t for t in tags if t in VOCAB]

    hits = [cat for cat, words in RULES.items() if any(w in text for w in words)]

    # 1. 文化特征明显时不存在体育标签（演唱会/电影/影帝被误判为体育）
    if "文化" in hits and "体育" not in hits and "体育" in tags:
        tags.remove("体育")

    # 1b. 社区活动里的「趣味运动会」不算体育
    if (any(w in text for w in ["社区", "居民", "小区", "业主"])
            and not any(w in text for w in ["球", "联赛", "冠军", "世界杯", "奥运"])):
        if "体育" in tags:
            tags.remove("体育")

    # 2. 补齐强特征标签
    for cat in hits:
        if cat not in tags and len(tags) < 3:
            tags.append(cat)

    # 3. 仍不足 3 个，用所属分类的默认标签补齐
    for cat in CAT_DEFAULT.get(category_id, ["民生", "文化", "经济"]):
        if len(tags) >= 3:
            break
        if cat not in tags:
            tags.append(cat)

    return tags


async def main():
    apply = "--apply" in sys.argv
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(News))).scalars().all()
        changed = 0
        for n in rows:
            old = [t for t in (n.tags or "").split(",") if t]
            new = normalize(list(old), n.title or "", n.description or "", n.category_id)
            if new != old and new:
                changed += 1
                if changed <= 20:
                    print(f"{n.id} {n.title[:24]}: {old} -> {new}")
                if apply:
                    n.tags = ",".join(new)
        if apply:
            await db.commit()
        print(f"\n共 {len(rows)} 条，需调整 {changed} 条，{'已写入' if apply else '未写入（预览）'}")


asyncio.run(main())