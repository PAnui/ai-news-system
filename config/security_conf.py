# JWT 配置（开发环境用，上线前换成环境变量）
SECRET_KEY = "dev-secret-key-change-in-production-2024"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 小时
