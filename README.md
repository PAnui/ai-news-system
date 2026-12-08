# AI 新闻资讯系统

基于 FastAPI + Vue3 + MySQL + Redis 的全栈新闻资讯平台，接入 DeepSeek 大模型实现 RAG 智能问答。

## 技术栈

**后端**
- FastAPI（异步 Web 框架）
- SQLAlchemy 2.0 + aiomysql（异步 ORM）
- Redis（旁路缓存 Cache-Aside）
- DeepSeek API（流式生成）
- 阿里云百炼（`text-embedding-v3` 向量化 + `gte-rerank-v2` 重排）
- numpy（内存矩阵余弦检索）
- JWT 鉴权 + bcrypt 密码加密

**前端**
- Vue3 + Vite
- Vant UI（移动端组件库）
- Pinia（状态管理）

## 功能模块

- 用户：注册、登录、获取/修改个人信息、修改密码
- 新闻：分类列表、分页、详情、相关推荐、标签筛选、标题搜索（命中词高亮）
- 收藏：检查状态、添加、取消、列表、清空
- 浏览历史：添加、列表、删除单条、清空
- AI 问答：RAG 检索增强（向量召回 + rerank 精排 + 关键词/标签补足），基于新闻库内容流式回答，回答下方带可点击的引用来源卡片
- AI 标签：自动给新闻打标签，支持标签筛选与标签召回

## 环境要求

- Python 3.10+
- Node.js 18+
- MySQL 8.0
- Redis 5.0+

## 快速启动

```bash
# 1. 起依赖服务（Windows 下直接双击也行）
#    MySQL 与 Redis 需先用本机安装目录里的启动脚本拉起

# 2. 后端
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn main:app --reload

# 3. 前端
cd xwzx-news
npm install
npm run dev
```

浏览器打开 http://localhost:5173 ，后端接口文档 http://127.0.0.1:8000/docs 。

> Vite 7 只监听 IPv6，访问请用 `localhost`，不要用 `127.0.0.1:5173`。

## 配置

复制 `.env.example` 为 `.env` 后填写：

| 变量 | 说明 |
| --- | --- |
| `DEEPSEEK_API_KEY` | DeepSeek 密钥，AI 问答与打标签都需要 |
| `DEEPSEEK_API_URL` | 默认 `https://api.deepseek.com/chat/completions` |
| `DEEPSEEK_MODEL` | 默认 `deepseek-chat` |
| `DASHSCOPE_API_KEY` | 阿里云百炼密钥，向量化与重排都需要，不填则 RAG 自动降级为关键词检索 |
| `DATABASE_URL` | 数据库连接串，不填默认 `root:root@localhost:3306/news_app` |
| `SECRET_KEY` | JWT 签名密钥，不填会用开发默认值并打印警告 |

数据库连接在 `config/db_conf.py`，Redis 连接在 `config/cache_conf.py`。

## 数据初始化

```bash
# 1. 建表并导入新闻（含 news_vector 向量表结构）
#    想导入到别的库名，先改 database.sql 第 5 行的 USE news_app
mysql -uroot -p news_app < database.sql

# 2. 打标签（调用 DeepSeek，403 条几分钱）
python add_tags.py

# 3. 规则复核，修正明显错配的标签
python review_tags.py --apply

# 4. 生成新闻向量写入 news_vector（约 40 秒、3.2 万 token，幂等可重复跑）
python embed_news.py

# 5. 按标签回填封面插画（可选，不做的话配图是占位外链）
python fix_covers.py --apply
```

五步跑完 RAG 才是完整的。如果跳过第 4 步，`news_vector` 是空表，问答会自动降级成关键词检索——能答，但不认同义词。

标签体系是 12 词固定词表：政策、经济、科技、民生、国际、军事、教育、医疗、文化、体育、环保、交通。每条新闻固定 3 个标签，同义只保留一个，便于筛选与检索。

## RAG 检索策略

`routers/ai.py` 的 `retrieve()` 做三路召回，取前 4 条拼进 system prompt：

1. **向量召回**（主力）：阿里云百炼 `text-embedding-v3`（1024 维）把问题编码成向量，与库内 403 条新闻向量做余弦比对，≥0.48 视为相关。能命中同义说法（「电动车」→ 新能源汽车），这是纯字面匹配做不到的；
2. **重排**：向量只取「意思像不像」，所以先捞 10 条候选交给 `gte-rerank-v2` 逐条对比问句，再取前 4 条。实测相关项 0.18、无关项 0.006，能把「看着像但答不上」的条目压下去；
3. **关键词召回**补足：向量结果不足 4 条时，去掉提问用语后切词，多词 OR 匹配标题、摘要、正文；
4. **标签召回**补足：问题里的词先映射到标签词表（如「AI」「芯片」→ 科技），再按标签取热门新闻；
5. **最新新闻兜底**：全都空着时用最新几条，避免模型完全没有上下文。

向量链路的三段：`embed_news.py` 批量入库 → `utils/vector_store.py` 加载内存矩阵并检索 → `utils/rerank.py` 精排 → `retrieve()` 融合。任意一环挂掉都自动降级：rerank 失败退回余弦顺序，向量服务失败退回关键词检索，问答不会中断。

**引用回传**：`/api/ai/chat` 在正文流之前先推一个 `{"type":"references"}` 事件，带 4 条新闻的 id、标题、封面、标签、日期；前端在回答下方渲染成可点卡片，点进去跳详情页。system prompt 要求模型用 `[1]`、`[2]` 标注引用编号，与卡片序号一一对应，且不再自己罗列来源清单。

首次部署需要跑一次 `python embed_news.py`（403 条约 40 秒、3.2 万 token），之后新闻不变就不用重跑；改模型或维度须加 `--force` 全量重算。

## 项目结构

```
├── config/          # 数据库、Redis、JWT 配置
├── routers/         # 路由：users, news, favorite, history, ai
├── crud/            # 数据库操作封装
├── models/          # SQLAlchemy ORM 模型
├── schemas/         # Pydantic 请求/响应模型
├── cache/           # Redis 业务缓存
├── utils/           # 鉴权、加密、响应封装、限流与降级
│   ├── vector_store.py  # 向量检索：内存矩阵 + 余弦 + Redis 查询缓存
│   └── rerank.py        # 重排：gte-rerank-v2 交叉编码
├── add_tags.py      # 批量打标签脚本
├── review_tags.py   # 标签规则复核脚本
├── embed_news.py    # 批量生成新闻向量脚本
├── fix_covers.py    # 按标签回填封面插画
├── check_embedding.py  # embedding 接口自检
├── check_rerank.py     # rerank 接口自检
├── test_rag.py      # RAG 召回自检（不经过 HTTP、不调大模型）
└── xwzx-news/       # Vue3 前端
```

## 已知限制

- 配图为 12 个标签 × 3 张的扁平插画（`xwzx-news/public/covers`），按标签和标题关键词分配，同一标签下若干条新闻会共用同一张图，不是逐条定制。`database.sql` 里 `image` 是占位外链，跑一次 `python fix_covers.py --apply` 就按标签回填成本地插画。
- 新闻数据为静态导入，没有后台编辑与新增接口，因此缓存不做主动失效，只靠 TTL 过期。
- 新增新闻后向量表不会自动更新，需要重跑 `python embed_news.py`（幂等，只补缺的）。
- 浏览量按「同一 IP 30 分钟去重」计数，多设备/多 IP 仍会重复计。