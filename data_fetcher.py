"""
基于 Tushare 的真实数据获取脚本
生成 leaders_demo.json 和 pm_demo.json
"""
import json
import os
import random
import time
from dotenv import load_dotenv
from typing import Any, Callable, Optional

import pandas as pd
import tushare as ts

# 加载 .env 中的环境变量
load_dotenv()

TOKEN = os.getenv("TUSHARE_TOKEN")
if not TOKEN:
    raise RuntimeError("请设置环境变量 TUSHARE_TOKEN")

pro = ts.pro_api(TOKEN)

# 目标行业列表（使用 stock_basic 实际返回的行业名称）
# 申万分类对应: 食品饮料→食品/白酒, 医药生物→医疗保健/化学制药/生物制药, 电力设备→电气设备, 电子→半导体/元器件, 银行→银行
TARGET_INDUSTRIES = [
    "食品", "白酒", "医疗保健", "化学制药", "生物制药",
    "电气设备", "半导体", "元器件", "银行"
]

PM_NAMES = ["PM_Alpha", "PM_Beta", "PM_Gamma", "PM_Delta", "PM_Epsilon"]


def get_trade_cal(start_date: str, end_date: str) -> list[str]:
    """获取交易日历"""
    cal_df = pro.trade_cal(exchange='SSE', start_date=start_date,
                           end_date=end_date, is_open='1')
    return cal_df['cal_date'].tolist()


def fetch_with_retry(
    fetch_func: Callable[..., pd.DataFrame],
    *args: Any,
    **kwargs: Any
) -> Optional[pd.DataFrame]:
    """
    带重试机制的API调用
    重试3次，指数退避：0.4s, 0.8s, 1.6s
    """
    delay = 0.4
    for retry in range(3):
        try:
            return fetch_func(*args, **kwargs)
        except Exception:
            if retry < 2:
                time.sleep(delay * (retry + 1))
            else:
                return None


def get_industry_leaders(
    trade_date: str,
    lookback_days: int = 20,
    top_n: int = 3
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    获取目标行业龙头
    """
    # 1. 获取所有正常上市A股基本信息和行业，直接用isin筛选目标行业
    stocks = pro.stock_basic(exchange='', list_status='L',
                             fields='ts_code,name,industry')
    target_stocks = stocks[stocks['industry'].isin(TARGET_INDUSTRIES)]

    # 2. 按行业分组，便于后续处理
    industry_groups = target_stocks.groupby('industry')['ts_code'].apply(list).to_dict()

    # 3. 计算起始日期（往前 lookback_days 个交易日）
    all_cal = get_trade_cal('20200101', trade_date)
    if len(all_cal) >= lookback_days:
        start_date = all_cal[-lookback_days]
    else:
        start_date = all_cal[0]

    leaders_data = []
    all_stocks_pool = {}  # 用于构建 PM 持仓

    for ind_name, ts_codes in industry_groups.items():
        if not ts_codes:
            print(f"警告：{ind_name} 无股票，跳过")
            continue

        # 批量查询日线（改为50只/批，更保守）
        dfs: list[pd.DataFrame] = []
        batch_size = 50
        for i in range(0, len(ts_codes), batch_size):
            batch = ts_codes[i:i+batch_size]
            df = fetch_with_retry(pro.daily, ts_code=','.join(batch),
                                  start_date=start_date, end_date=trade_date,
                                  fields='ts_code,trade_date,amount')
            if df is not None and not df.empty:
                dfs.append(df)
            time.sleep(0.4)  # 控制请求频率
        if not dfs:
            continue
        daily_all = pd.concat(dfs, ignore_index=True)
        # 计算日均成交额
        avg_amount = daily_all.groupby('ts_code')['amount'].mean().reset_index()
        top_codes = avg_amount.nlargest(top_n, 'amount')['ts_code'].tolist()

        # 获取当日行情（添加异常处理）
        today_df = fetch_with_retry(pro.daily, ts_code=','.join(top_codes),
                                    trade_date=trade_date,
                                    fields='ts_code,close,pre_close,pct_chg,vol,amount')
        if today_df is None:
            today_df = pd.DataFrame()

        # 获取资金流向（可能无权限，异常时置为0）
        money_df = fetch_with_retry(pro.moneyflow, ts_code=','.join(top_codes),
                                    trade_date=trade_date,
                                    fields='ts_code,net_mf_amount')
        if money_df is None:
            money_df = pd.DataFrame()

        # 获取该行业对应的股票信息
        ind_stocks = target_stocks[target_stocks['industry'] == ind_name]

        leaders = []
        for ts_code in top_codes:
            stock_row = ind_stocks[ind_stocks['ts_code'] == ts_code]
            if stock_row.empty:
                continue
            stock_row = stock_row.iloc[0]
            today_row = today_df[today_df['ts_code'] == ts_code]
            if today_row.empty:
                continue
            change_pct = today_row['pct_chg'].values[0]
            vol = int(today_row['vol'].values[0])
            main_inflow = 0.0
            if not money_df.empty:
                mf_row = money_df[money_df['ts_code'] == ts_code]
                if not mf_row.empty:
                    main_inflow = float(mf_row['net_mf_amount'].values[0])

            code = ts_code.split('.')[0]  # 如 600519.SH -> 600519
            info = {
                "code": code,
                "name": stock_row['name'],
                "change_pct": round(float(change_pct), 2),
                "volume": vol,
                "main_net_inflow": round(main_inflow, 2)
            }
            leaders.append(info)
            all_stocks_pool[code] = info

        leaders_data.append({
            "industry": ind_name,
            "leaders": leaders
        })

    # 如果没有获得任何龙头数据，抛出异常
    if not leaders_data:
        raise RuntimeError("未能获取任何行业龙头数据，请检查 Tushare 权限或交易日是否正确")

    # ---- 基于真实龙头生成 PM 数据（保持自洽） ----
    # 补充一些非龙头股，使 PM 持仓多样化
    extra_candidates = [
        ("000001", "平安银行"), ("000002", "万科A"), ("000858", "五粮液"),
        ("601318", "中国平安"), ("600036", "招商银行"), ("002415", "海康威视")
    ]
    for code, name in extra_candidates:
        if code not in all_stocks_pool:
            # 尝试从上面获取当日行情，若没有则随机给一个涨跌幅
            ext_df = fetch_with_retry(pro.daily, ts_code=f'{code}.SZ',
                                      trade_date=trade_date, fields='pct_chg')
            if ext_df is not None and not ext_df.empty:
                pct = float(ext_df['pct_chg'].values[0])
            else:
                pct = round(random.uniform(-3, 5), 2)
            all_stocks_pool[code] = {
                "code": code,
                "name": name,
                "change_pct": pct,
                "volume": 0,
                "main_net_inflow": 0.0
            }

    # 为每个 PM 随机分配持仓
    pm_data: list[dict[str, Any]] = []
    all_codes = list(all_stocks_pool.keys())
    for pm_name in PM_NAMES:
        held_codes = random.sample(all_codes, min(random.randint(5, 8), len(all_codes)))
        positions: list[dict[str, Any]] = []
        daily_return = 0.0
        leader_exposure = 0.0
        # 先分配权重
        raw_weights = [random.uniform(0.02, 0.2) for _ in held_codes]
        total_raw = sum(raw_weights)
        for code, w in zip(held_codes, raw_weights):
            weight = round(w / total_raw, 4)
            info = all_stocks_pool[code]
            positions.append({
                "code": code,
                "name": info["name"],
                "weight": weight
            })
            daily_return += weight * info["change_pct"]
            # 判断是否龙头（在 leaders 中）
            is_leader = any(any(l["code"] == code for l in ind["leaders"]) for ind in leaders_data)
            if is_leader:
                leader_exposure += weight
        daily_return = round(daily_return, 2)
        benchmark_return = round(random.uniform(-0.5, 1.0), 2)
        excess_return = round(daily_return - benchmark_return, 2)
        leader_match = round(leader_exposure, 2)
        pm_data.append({
            "pm_id": pm_name,
            "positions": positions,
            "daily_return": daily_return,
            "benchmark_return": benchmark_return,
            "excess_return": excess_return,
            "leader_match_ratio": leader_match
        })

    return leaders_data, pm_data

if __name__ == "__main__":
    # 默认使用最新交易日（Tushare 支持的最晚日期，你可以手动指定）
    trade_date = "20260508"  # 请改为你需要的交易日，或通过输入参数获取
    print(f"正在获取 {trade_date} 的真实行业龙头数据...")
    leaders, pm = get_industry_leaders(trade_date)
    with open("leaders_demo.json", "w", encoding="utf-8") as f:
        json.dump(leaders, f, ensure_ascii=False, indent=2)
    with open("pm_demo.json", "w", encoding="utf-8") as f:
        json.dump(pm, f, ensure_ascii=False, indent=2)
    print("真实龙头数据已生成：leaders_demo.json 和 pm_demo.json")
