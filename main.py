"""
PM Review System - FastAPI Application
金融研报评审系统
"""
from fastapi import FastAPI

from api.leaders import router as leaders_router
from api.market import router as market_router
from api.pm import router as pm_router
from auth import TokenAuthMiddleware

app = FastAPI(
    title="PM Review System",
    description="金融研报智能评审系统 API",
    version="0.1.0"
)

# 注册认证中间件
app.add_middleware(TokenAuthMiddleware)

app.include_router(leaders_router)
app.include_router(pm_router)
app.include_router(market_router)


@app.get("/health")
def health_check():
    """健康检查端点"""
    return {"status": "healthy", "service": "pm_review_system"}


@app.get("/")
def root():
    """根路径"""
    return {"message": "PM Review System API", "docs": "/docs"}
