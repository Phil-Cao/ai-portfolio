# AI Portfolio — Project Status & Architecture

> 最后更新：2026-06-18 · 快速上手指南

---

## 1. 项目定位

AI 基础设施投资研究工具集。以 "3大项 + 3小项" 框架覆盖 **210+ 只标的**（美股 100+ / A股 100+ / 港股 80+），提供从全景研究 → 持仓管理 → 信号扫描 → AI 分析 → 走势跟踪的完整投资研究闭环。

---

## 2. 文件结构

```
Portfolio/
├── AI-catalog.html            # 🏠 主页面 — 投资机会全景图 (2,724 行)
├── AI-catalog-signals.html    # 📡 全景买卖点扫描 (481 行)
├── AI-portfolio-us.html       # 🇺🇸 美股持仓管理 (509 行)
├── AI-portfolio-cn.html       # 🇨🇳 A股持仓管理 (402 行)
├── AI-portfolio-hk.html       # 🇭🇰 港股持仓管理 (498 行)
├── AI-signals.html            # 📊 持仓信号分析 (275 行)
├── PROJECT_STATUS.md          # 📋 本文件
│
└── backend/
    ├── main.py                # FastAPI 路由中枢 (335 行, 11 个 API)
    ├── database.py            # 股票数据库 (~350 只) (388 行)
    ├── holdings.py            # 持仓 JSON 读写 + Pydantic 模型 (50 行)
    ├── quotes.py              # 实时行情 (新浪财经) + 缓存 (146 行)
    ├── signal_analysis.py     # 买卖点信号计算引擎 (327 行)
    ├── backtest.py            # 历史回测引擎 (601 行)
    ├── requirements.txt       # Python 依赖
    ├── start.bat              # Windows 启动脚本
    └── data/
        ├── holdings_us.json   # 美股持仓 (23 条)
        ├── holdings_cn.json   # A股持仓 (14 条)
        └── holdings_hk.json   # 港股持仓 (3 条)
```

---

## 3. 后端 API 一览

| 方法 | 路由 | 用途 |
|------|------|------|
| GET | `/api/search?q=&market=` | 股票搜索（本地库 + 新浪在线） |
| GET | `/api/quote?ticker=&market=` | 单只实时报价 |
| POST | `/api/quotes/batch` | 批量实时报价 |
| GET | `/api/holdings/{market}` | 读取持仓 JSON |
| POST | `/api/holdings/{market}` | 保存持仓 JSON |
| GET | `/api/health` | 健康检查 |
| GET | `/api/exchange-rate` | USD/CNY 汇率 |
| GET | `/api/exchange-rate/hkd` | HKD/CNY 汇率 |
| POST | `/api/signal-analysis` | 买卖点信号分析（60日K线） |
| GET | `/api/kline?ticker=&market=&days=` | 历史K线数据（最高365天） |
| POST | `/api/portfolio-history-backfill` | 持仓市值历史回填 |

### 启动方式

```bash
cd backend
pip install fastapi uvicorn           # 首次
python main.py                        # 启动于 http://127.0.0.1:8765
```

CORS 全开，前端可从任意 origin 访问。

---

## 4. AI-catalog.html — 主页面详解

### 4.1 全景研究区（上半部分）

| 板块 | 覆盖 | 子板块 |
|------|------|--------|
| ① 算 | 39 只 | 芯片设计 / 制造设备封装 / 服务器整机 / PCB载板 / EDA量子 |
| ② 存 | 13 只 | HBM / DRAM / NAND |
| ③ 电 | 25 只 | 核电电网 / 服务器电源UPS / AI数据中心托管 |
| ④ 散热 | 12 只 | 液冷 / 温控 |
| ⑤ 互联 | 24 只 | 光互联 / 光纤光缆 / 交换机芯片 / 高速铜缆 |
| ⑥ 云 | 27 只 | 云计算平台 / 企业AI软件 |
| ⑦ 物理AI | 13 只 | 机器人 / 自动驾驶 |
| 📈 ETF | 42 只 | 宽基 / 行业 / 杠杆 / 反向 |
| ⑩ 上游 | 45 只 | 铜稀土 / 锂电材料 / 储能 |
| ⑧ 其他 | 20 只 | 消费科技 / 金融科技 / 互联网 |

每个标的行 = **可点击** → 弹出 K 线蜡烛图 + 成交量柱状图（1年/6月/3月切换）。

### 4.2 投资组合综合分析区（下半部分，深色面板）

| 功能模块 | 说明 |
|----------|------|
| **Summary Cards** | 持仓总市值 / 总成本 / 未实现盈亏 / 现金占比 / 参考汇率 |
| **成本管理** | 手动设置累计总投入，自动计算累计总盈亏 |
| **投资分布饼状图** | Canvas 环形图，11 板块按颜色分块 + 百分比 |
| **板块配置比例** | 横向柱状图，按市值排序 |
| **前十大持仓** | 表格，含代码/市场/市值/占比 |
| **市场分布** | 柱状图：美股 vs A股 vs 港股 |
| **持仓概况** | 表格：持仓条数/盈亏状态/数据时间 |
| **市值走势图** | Canvas 折线图，每日自动落盘，周期切换 (1月/3月/6月/1年/2年/全部)，最多保留 5 年 |
| **AI 分析面板** | 调用 LLM，4 维度分析（估值/板块/风险/操作建议） |
| **信号分析面板** | 持仓买卖点扫描 + AI 信号解读 |

### 4.3 关键 JS 函数

| 函数 | 行号 | 作用 |
|------|------|------|
| `attachRowAttrs()` | ~1637 | 给每行加 `data-ticker`/`data-market` |
| `drawChart(klines)` | ~1718 | Canvas 蜡烛图 + 成交量 |
| `refreshDashboard()` | ~1915 | 一键更新所有持仓数据和图表 |
| `drawPieChart()` | ~2178 | Canvas 环形饼状图 |
| `saveDailySnapshot()` | ~2307 | 每日市值落盘 localStorage |
| `drawValueHistoryChart()` | ~2335 | 市值走势折线图（自愈式回填） |
| `refreshCatalogPrices()` | ~2645 | 从 API 拉实时价更新全景图表格 |

### 4.4 数据存储

| Key | 存储位置 | 内容 |
|-----|----------|------|
| `ai-portfolio-us` | localStorage | 美股持仓 |
| `ai-portfolio-cn` | localStorage | A股持仓 |
| `ai-portfolio-hk` | localStorage | 港股持仓 |
| `ai-portfolio-total-capital` | localStorage | 累计总投入 |
| `ai-portfolio-value-history` | localStorage | 每日市值快照 `[{date, value}]` |

---

## 5. 持仓管理页面（US / CN / HK）

三个页面结构一致：
- 顶部汇总行（总市值/总成本/盈亏）
- 板块配置柱状图
- 持仓表格（按板块分组，含实时价/市值/盈亏/盈亏%）
- 模态弹窗添加/编辑（搜索自动补全 + 自动填入名称/价格/板块）
- CSV 导出 + 重置
- 双重持久化：localStorage + 后端 JSON API

---

## 6. 信号系统

### 信号类型

| 代码 | 方向 | 名称 | 触发条件 |
|------|------|------|----------|
| S2 | 🔴 卖 | 高位放量滞涨 | 近60日高点 + 量>2倍 + 未突破 |
| S1 | 🔴 卖 | 连续放量加速上涨 | 4+连阳 + 量递增 + 加速 |
| S3 | 🔴 卖 | 连续阴跌无止跌 | 4+连阴 + 无筑底形态 |
| B1 | 🟢 买 | 低位缩量筑底 | 近60日低点 + 量<70%均量 + 窄幅 |
| B3 | 🟢 买 | 缩量涨停/大涨 | ≥9.5%涨幅 + 量<前日90% |
| B4 | 🟢 买 | 放量突破压力位 | 近20日高点 + 量>1.5倍 + ≥2%涨幅 |

### 使用入口

- **AI-catalog-signals.html** — 扫描全部 ~210 只标的
- **AI-signals.html** — 仅扫描当前持仓
- **AI-catalog.html 下半部分** — 内置信号面板

---

## 7. 数据源

| 数据 | 来源 | 方式 |
|------|------|------|
| US 实时行情 | 新浪财经 `gb_*.js` | curl subprocess |
| CN 实时行情 | 新浪财经 `sh/sz*.js` | curl subprocess |
| HK 实时行情 | 新浪财经 `rt_hk*.js` | curl subprocess |
| US K线历史 | NASDAQ free API | urllib |
| CN K线历史 | 新浪财经 JSON API | curl subprocess |
| USD/CNY 汇率 | 新浪财经 `fx_susdcny` | curl subprocess |
| 股票搜索 | 新浪财经 `suggest` API | curl subprocess |

---

## 8. 常用操作

```bash
# 启动后端
cd backend && python main.py

# 停止后端 (Ctrl+C 或关闭终端窗口)

# 查看日志 (stdout)

# 测试 API
curl http://127.0.0.1:8765/api/health
curl "http://127.0.0.1:8765/api/kline?ticker=NVDA&market=us&days=5"
```

---

## 9. 注意事项

- 所有前端页面通过 `file://` 协议打开，依赖后端 `http://127.0.0.1:8765` 提供 API
- CORS 已全开（`allow_origins=["*"]`）
- 行情缓存 5 分钟（内存），历史 K 线不缓存
- 市值走势图首次加载需等 `refreshDashboard` 完成后自动回填
- 回测引擎 (`backtest.py`) 为离线工具，不通过 API 暴露
