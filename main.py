"""FastAPI 入口：AI 新闻资讯系统"""
from dotenv import load_dotenv
load_dotenv()  # 加载 .env 环境变量

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, HTMLResponse
from routers import news, users, favorite, history, ai
from fastapi.middleware.cors import CORSMiddleware

# 关掉默认 /docs（jsdelivr CDN 国内访问慢/白屏），下面自己写一个用国内 CDN 的
app = FastAPI(docs_url=None, redoc_url="/redoc")

# 跨域中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 全局异常处理器：统一捕获未处理异常，返回 JSON 格式错误信息
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    from fastapi import HTTPException
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.status_code, "message": exc.detail, "data": None}
        )
    print(f"[未捕获异常] {request.url.path} -> {exc}")
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "服务器内部错误", "data": None}
    )


# 自定义 /docs，用七牛云 staticfile CDN（国内可达）
@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui():
    return HTMLResponse("""
<!DOCTYPE html>
<html>
<head>
  <link rel="stylesheet" href="https://cdn.staticfile.org/swagger-ui/5.17.14/swagger-ui.min.css">
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://cdn.staticfile.org/swagger-ui/5.17.14/swagger-ui-bundle.min.js"></script>
  <script>
    window.onload = () => {
      window.ui = SwaggerUIBundle({
        url: '/openapi.json',
        dom_id: '#swagger-ui',
      });
    };
  </script>
</body>
</html>
""")


@app.get("/")
async def root():
    return {"message": "Hello World"}

# 挂载路由/注册路由
app.include_router(news.router)
app.include_router(users.router)
app.include_router(favorite.router)
app.include_router(history.router)
app.include_router(ai.router)
