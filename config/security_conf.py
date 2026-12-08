import os

# JWT 配置：优先读环境变量，没配才用开发默认值
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production-2024")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24))  # 默认 24 小时

if SECRET_KEY.startswith("dev-secret-key"):
    print("[警告] SECRET_KEY 正在使用开发默认值，上线前请在 .env 里配置 SECRET_KEY")