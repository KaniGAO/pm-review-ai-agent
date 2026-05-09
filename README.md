# PM 每日复盘 AI Agent（Demo）

> 基于本地 Dify + FastAPI + Tushare 的自动化复盘系统，每日收盘后自动生成行业龙头分析、PM 收益排名及 AI 点评，并推送至飞书。

## 📌 项目概述

本项目实现以下自动化流程：
1. 从 Tushare 获取真实 A 股行业龙头数据（按成交额排序）
2. 结合 PM 持仓与收益数据（Demo 阶段为模拟数据）
3. 调用大模型生成专业复盘点评
4. 组装为结构化报告，推送至飞书群
5. 支持定时自动运行（交易日下午 15:30）

## 🏗️ 架构概览

【在此处插入架构图，或粘贴以下 Mermaid 代码到支持 Mermaid 的 Markdown 渲染器中查看】

​```mermaid
graph TD
    A[Tushare 真实行情] --> B[FastAPI 数据服务]
    C[模拟 PM 持仓] --> B
    B --> D[Dify Chatflow]
    D --> E[LLM 点评生成]
    D --> F[报告组装]
    F --> G[飞书推送]
    D --> H[WebUI 追问]
​```

## 🚀 快速启动

### 1. 环境要求

- Python 3.10+
- Docker & Docker Compose
- Tushare Pro Token（免费注册于 https://tushare.pro）
- 飞书机器人 Webhook（可选，用于推送）

### 2. 部署 Dify

​```bash
git clone https://github.com/langgenius/dify.git
cd dify/docker
cp .env.example .env
# 编辑 .env，确保 TZ=Asia/Shanghai
docker compose up -d
​```
访问 http://localhost 完成 Dify 初始化。

### 3. 启动数据服务

​```bash
cd pm_review_system
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入：
#   TUSHARE_TOKEN=你的token
#   API_TOKEN=demo_token_2026

# 启动 FastAPI
uvicorn main:app --host 0.0.0.0 --port 5100
​```

验证：浏览器访问 http://localhost:5100/docs，应看到 4 个 API 端点。

### 4. 导入 Dify 工作流

1. 登录 Dify，进入"工作室"
2. 点击"导入应用"，选择本项目的 `dify_chatflow.yml`
3. 导入后打开应用，检查各节点配置：
   - Code节点"数据获取"：确认 `host.docker.internal` 可访问宿主机
   - LLM节点：在右上角"设置→模型供应商"中配置 DeepSeek 等模型
   - Code节点"飞书推送"：将 `FEISHU_WEBHOOK` 替换为你的真实 URL
4. 开启"定时运行"，Cron 设为 `0 30 7 * * 1-5`（UTC，对应北京时间 15:30）

### 5. 手动测试

1. 在 Chatflow 画布点击"运行"，`trade_date` 留空
2. 观察各节点逐个变绿
3. 检查飞书群是否收到报告卡片

## 🎬 演示截图

### 1. FastAPI Swagger — 数据服务层

![FastAPI Swagger](photos/01-fastapi-swagger.png)

### 2. Dify Chatflow — 工作流画布

![Dify Canvas](photos/02-dify-canvas.png)

### 3. 运行成功 — 节点全绿通过

![Run Success](photos/03-run-success.png)

### 4. 飞书推送 — 报告卡片

![Feishu Card](photos/04-feishu-card.png)

## 📂 项目结构

​```
pm_review_system/
├── main.py              # FastAPI 入口
├── auth.py              # Token 认证中间件
├── data_fetcher.py      # Tushare 龙头数据获取脚本
├── api/
│   ├── __init__.py
│   ├── leaders.py       # 行业龙头 API
│   ├── pm.py            # PM 持仓与表现 API
│   └── market.py        # 市场指数 API
├── data/                # 数据文件目录
│   ├── leaders_demo.json
│   └── pm_demo.json
├── requirements.txt     # Python 依赖
├── .env.example         # 环境变量模板
├── dify_chatflow.yml    # Dify 工作流导出文件
├── README.md            # 本文件
└── photos/              # 演示截图
​```

## 🔐 安全说明

- Demo 阶段使用模拟 PM 数据，不含真实持仓
- API 强制 Token 认证
- 生产环境需切换为本地 LLM，禁止持仓数据出网
- 所有服务仅监听内网地址

## 🔜 下一步扩展

- 接入 Wind 实时数据，替换 Tushare
- 部署本地 LLM（Ollama + Qwen），彻底数据不出网
- 增加历史数据库，支持图表追问（"画出本周 PM 收益曲线"）
- 添加邮件推送，覆盖非飞书用户