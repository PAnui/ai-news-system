# AI 新闻资讯系统

基于 FastAPI + Vue3 + MySQL + Redis 的全栈新闻资讯平台，接入 DeepSeek 大模型实现 RAG 智能问答。

## 技术栈

**后端**
- FastAPI（异步 Web 框架）
- SQLAlchemy 2.0 + aiomysql（异步 ORM）
- Redis（旁路缓存 Cache-Aside）
- DeepSeek API（流式输出 + RAG 检索增强）
- JWT 鉴权 + bcrypt 密码加密

**前端**
- Vue3 + Vite
- Vant UI（移动端组件库）
- Pinia（状态管理）

## 功能模块

- 用户：注册、登录、获取/修改个人信息、修改密码
- 新闻：分类列表、分页、详情、相关推荐
- 收藏：检查状态、添加、取消、列表、清空
- 浏览历史：添加、列表、删除单条、清空
- AI 问答：RAG 检索增强，基于新闻库内容流式回答
- AI 标签：自动给新闻打标签，支持标签筛选

## 快速启动

```bash
# 后端
pip install -r requirements.txt
python -m uvicorn main:app --reload

# 前端
cd xwzx-news
npm install
npm run dev
```

浏览器打开 http://localhost:5173

## 配置

复制 `.env.example` 为 `.env`，填入自己的数据库和 DeepSeek API Key。

## 项目结构

```
├── config/          # 数据库、Redis、JWT 配置
├── routers/        # 路由：users, news, favorite, history, ai
├── crud/           # 数据库操作封装
├── models/        # SQLAlchemy ORM 模型
├── schemas/        # Pydantic 请求/响应模型
├── cache/          # Redis 业务缓存
├── utils/          # 鉴权、加密、响应封装
└── xwzx-news/      # Vue3 前端
```
