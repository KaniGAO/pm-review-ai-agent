"""
Token 认证中间件
所有受保护端点需携带 X-API-Token 请求头
/health 和 / 端点豁免认证
"""
import json
import os

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

API_TOKEN = os.getenv("API_TOKEN", "demo_token_2026")


class TokenAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 跳过健康检查和根路径
        if request.url.path in ("/health", "/", "/docs", "/openapi.json"):
            return await call_next(request)

        token = request.headers.get("X-API-Token") or request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token:
            return JSONResponse(
                status_code=401,
                content={"detail": "缺少认证 Token，请在请求头中提供 X-API-Token"}
            )
        if token != API_TOKEN:
            return JSONResponse(
                status_code=403,
                content={"detail": "Token 无效"}
            )
        return await call_next(request)
