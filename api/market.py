"""
市场指数 API 路由
返回市场基准指数数据（Demo 阶段使用模拟数据）
"""
from fastapi import APIRouter, Query

router = APIRouter()

# 模拟数据（后续可接入真实指数源如 Tushare / Wind）
MOCK_INDEX = {
    "沪深300": {
        "code": "000300",
        "name": "沪深300",
        "change_pct": 0.32,
        "close": 4215.60
    },
    "中证500": {
        "code": "000905",
        "name": "中证500",
        "change_pct": -0.15,
        "close": 6032.10
    }
}


@router.get("/api/v1/market/index")
async def get_market_index(
    trade_date: str = Query(None, description="交易日，格式 YYYYMMDD")
):
    """
    返回市场基准指数数据。
    当前 Demo 阶段返回模拟数据，后续可接入 Tushare 真实指数行情。
    """
    return {"data": list(MOCK_INDEX.values()), "trade_date": trade_date or "latest"}
