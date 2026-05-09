"""
PM 收益与持仓 API 路由
读取 pm_demo.json 返回 PM 持仓和表现数据
"""
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

DATA_DIR = Path(__file__).parent.parent
PM_FILE = DATA_DIR / "pm_demo.json"


@router.get("/api/v1/pm/positions")
async def get_pm_positions(
    trade_date: str = Query(None, description="交易日，格式 YYYYMMDD")
):
    """返回所有PM的持仓列表（含股票代码、名称、权重）。"""
    if not PM_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="数据文件 pm_demo.json 不存在，请先运行 data_fetcher.py"
        )
    try:
        with open(PM_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"读取数据文件失败: {str(e)}"
        )

    positions_data: list[dict] = []
    for pm in data:
        positions_data.append({
            "pm_id": pm["pm_id"],
            "positions": pm["positions"]
        })
    return {"data": positions_data, "trade_date": trade_date or "latest"}


@router.get("/api/v1/pm/performance")
async def get_pm_performance(
    trade_date: str = Query(None, description="交易日，格式 YYYYMMDD")
):
    """返回所有PM的收益表现（日收益、基准收益、超额收益、龙头匹配度）。"""
    if not PM_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="数据文件 pm_demo.json 不存在，请先运行 data_fetcher.py"
        )
    try:
        with open(PM_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"读取数据文件失败: {str(e)}"
        )

    performance_data: list[dict] = []
    for pm in data:
        performance_data.append({
            "pm_id": pm["pm_id"],
            "daily_return": pm["daily_return"],
            "benchmark_return": pm["benchmark_return"],
            "excess_return": pm["excess_return"],
            "leader_match_ratio": pm["leader_match_ratio"]
        })
    return {"data": performance_data, "trade_date": trade_date or "latest"}
