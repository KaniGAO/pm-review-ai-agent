"""
行业龙头 API 路由
读取 leaders_demo.json 返回行业龙头数据
"""
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

# 数据文件路径（相对于项目根目录）
DATA_DIR = Path(__file__).parent.parent
LEADERS_FILE = DATA_DIR / "leaders_demo.json"


@router.get("/api/v1/leaders")
async def get_leaders(
    trade_date: str = Query(None, description="交易日，格式 YYYYMMDD，暂仅支持读取本地文件")
):
    """
    返回行业龙头数据。
    当前 Demo 阶段读取本地 leaders_demo.json，trade_date 参数预留。
    """
    if not LEADERS_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="数据文件 leaders_demo.json 不存在，请先运行 data_fetcher.py"
        )
    try:
        with open(LEADERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"读取数据文件失败: {str(e)}"
        )
    return {"data": data, "trade_date": trade_date or "latest"}
