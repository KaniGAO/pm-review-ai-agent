# PM Review AI Agent

<p align="center">
  <strong>基于 Dify + FastAPI + Tushare 的每日复盘自动化系统</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.100+-green.svg" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Dify-Chatflow-orange.svg" alt="Dify" />
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License" />
</p>

---

## 功能特性

| 特性 | 说明 |
|------|------|
| **实时数据获取** | 从 Tushare 拉取 A 股行业龙头数据，按成交额自动排序 |
| **PM 收益分析** | 结合持仓与收益数据，计算超额收益、龙头匹配度等指标 |
| **AI 智能点评** | 调用大模型（Qwen/DeepSeek）生成专业复盘报告 |
| **多渠道推送** | 支持飞书卡片消息推送，含市场概况、龙头 Top5、PM 排名 |
| **定时自动化** | Dify Cron 调度，每个交易日 15:30 自动运行 |

---

## 系统架构

```mermaid
graph TB
    subgraph DATA["📊 数据源层"]
        TUSHARE[(Tushare Pro API)]
        PM_DATA[(PM 模拟数据)]
    end

    subgraph SERVICE["⚙️ 服务层"]
        FASTAPI[("FastAPI :5100")]
        LEADERS[/行业龙头 API/]
        PM_API[/PM 持仓 & 表现 API/]
        MARKET[/市场指数 API/]
    end

    subgraph AI["🤖 AI 引擎层"]
        DIFFY[Dify Chatflow]
        LLM[(LLM 点评)]
        REPORT[报告组装 Markdown]
    end

    subgraph OUTPUT["📤 输出层"]
        FEISHU((飞书群推送))
        WEBUI[WebUI 追问]
    end

    TUSHARE --> FASTAPI
    PM_DATA --> FASTAPI
    FASTAPI --> LEADERS
    FASTAPI --> PM_API
    FASTAPI --> MARKET
    LEADERS --> DIFFY
    PM_API --> DIFFY
    MARKET --> DIFFY
    DIFFY --> LLM
    LLM --> REPORT
    REPORT --> FEISHU
    REPORT --> WEBUI

    classDef dataStyle fill:#e1f5fe,stroke:#0288d1,color:#01579b
    classDef serviceStyle fill:#f3e5f5,stroke:#7b1fa2,color:#4a148c
    classDef aiStyle fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef outputStyle fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20

    class TUSHARE,PM_DATA dataStyle
    class FASTAPI,LEADERS,PM_API,MARKET serviceStyle
    class DIFFY,LLM,REPORT aiStyle
    class FEISHU,WEBUI outputStyle
```

---

## 快速启动

### 前置条件

- [x] Python 3.10+
- [x] Docker & Docker Compose（用于部署 Dify）
- [x] Tushare Pro Token（[免费注册](https://tushare.pro)）
- [x] 飞书机器人 Webhook（可选）

### 第一步：部署 Dify

```bash
git clone https://github.com/langgenius/dify.git
cd dify/docker
cp .env.example .env
# 编辑 .env：设置 TZ=Asia/Shanghai
docker compose up -d
```
访问 `http://localhost` 完成初始化。

### 第二步：启动数据服务

```bash
cd pm_review_system
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# 编辑 .env，填入你的 Tushare Token：
#   TUSHARE_TOKEN=你的token
#   API_TOKEN=demo_token_2026

uvicorn main:app --host 0.0.0.0 --port 5100
```

验证：浏览器访问 `http://localhost:5100/docs`，应看到 4 个 API 端点。

### 第三步：导入工作流

1. 登录 Dify → 工作室 → 导入应用 → 选择 `dify_chatflow.yml`
2. 检查节点配置：
   - **数据获取**：确认 `host.docker.internal` 可访问宿主机
   - **LLM**：设置 → 模型供应商中配置 Qwen / DeepSeek
   - **飞书推送**：将 `YOUR_FEISHU_WEBHOOK_URL` 替换为真实地址
3. 开启定时运行：Cron `0 30 7 * * 1-5`（UTC = 北京时间 15:30）

### 手动测试

在 Chatflow 画布点击「运行」，`trade_date` 留空即可。观察节点逐个变绿后，检查飞书群是否收到报告。

---

## 演示截图

### 数据服务 — FastAPI Swagger UI

![FastAPI Swagger](photos/01-fastapi-swagger.png)

> 4 个 API 端点全部上线，支持 Token 认证和在线调试

---

### AI 工作流 — Dify Chatflow 画布

![Dify Canvas](photos/02-dify-canvas.png)

> 7 个节点串联完整流程：数据拉取 → 指标计算 → LLM 点评 → 报告组装 → 飞书推送

---

### 执行结果 — 节点全绿通过

![Run Success](photos/03-run-success.png)

> 所有节点执行成功，各阶段数据正确流转

---

### 推送效果 — 飞书卡片消息

![Feishu Card](photos/04-feishu-card.png)

> 结构化报告自动推送至飞书群，包含市场概况、龙头 Top5、PM 排名、AI 点评

---

## 项目结构

```
pm_review_system/
├── main.py              # FastAPI 应用入口
├── auth.py              # Token 认证中间件
├── data_fetcher.py      # Tushare 行业龙头数据获取
├── api/
│   ├── __init__.py
│   ├── leaders.py       # GET /api/v1/leaders
│   ├── pm.py            # GET /api/v1/pm/{positions,performance}
│   └── market.py        # GET /api/v1/market/index
├── data/
│   ├── leaders_demo.json
│   └── pm_demo.json
├── requirements.txt     # Python 依赖
├── .env.example         # 环境变量模板
├── dify_chatflow.yml    # Dify 工作流导出（可直接导入）
├── README.md
└── photos/              # 项目演示截图
```

---

## 安全说明

- Demo 阶段使用模拟 PM 数据，不含真实持仓信息
- 所有 API 强制 Token 认证（`X-API-Token` Header）
- 生产环境建议切换为本地 LLM，禁止敏感数据出网
- `.env` 文件已在 `.gitignore` 中排除，不会提交到仓库

---

## 技术栈

| 组件 | 用途 |
|------|------|
| **Python 3.10+** | 运行时环境 |
| **FastAPI + Uvicorn** | 高性能异步 API 服务 |
| **Tushare Pro** | A 股行情数据源 |
| **Dify (Docker)** | 低代码 AI 工作流引擎 |
| **通义千问 Qwen** | 大语言模型（LLM 点评） |
| **飞书开放平台** | 消息卡片推送 |

---

## 后续规划

- [ ] 接入 Wind/Bloomberg 实时数据
- [ ] 部署本地 LLM（Ollama + Qwen），实现数据不出网
- [ ] 引入 SQLite 历史库，支持图表追问（"画出本周 PM 曲线"）
- [ ] 增加邮件/企微多渠道推送

---

<p align="center">
  <sub>Licensed under the MIT License</sub>
</p>
