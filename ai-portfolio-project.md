---
name: ai-portfolio-project
description: AI 基础设施投资组合管理系统 — HTML 前端 + Python FastAPI 后端，覆盖 A 股+美股+港股，含全景图、持仓管理、信号扫描、回测引擎、综合分析仪表板
metadata:
  node_type: memory
  type: project
  originSessionId: 2c137147-184b-4281-9bff-f2008bd37361
---

# AI Infrastructure Portfolio Management System

> 面向 AI 基础设施赛道的个人投资研究工具集。纯前端 HTML + Python FastAPI 后端，覆盖美股 / A 股 / 港股三个市场 210+ 只标的，提供从全景研究 → 持仓管理 → 量化信号 → 回测验证 → 走势跟踪的完整闭环。

---

## 1. 项目规模

| 维度 | 数据 |
|------|------|
| 总代码行数 | **6,736 行** |
| 前端文件 | 6 个 HTML 单文件应用 (4,889 行) |
| 后端文件 | 7 个 Python 模块 (1,847 行) |
| 覆盖标的 | 美股 100+ / A 股 100+ / 港股 80+ |
| API 端点 | 11 个 RESTful 接口 |
| 技术信号 | 6 种量化买卖点 (3 买 + 3 卖) |

---

## 2. 文件结构

```
Portfolio/
├── README.md                         # 项目说明 (面向 GitHub 访客)
├── PROJECT_STATUS.md                  # 技术文档 — 架构与快速上手指南
├── ai-portfolio-project.md           # 本文件 — 完整组织架构与实现细节
│
├── AI-catalog.html                   # 🏠 主页面 — 投资机会全景图 + 综合仪表板 (2,724 行)
├── AI-catalog-signals.html           # 📡 全景买卖点扫描 (481 行)
├── AI-portfolio-us.html              # 🇺🇸 美股持仓管理 (509 行)
├── AI-portfolio-cn.html              # 🇨🇳 A股持仓管理 (402 行)
├── AI-portfolio-hk.html              # 🇭🇰 港股持仓管理 (498 行)
├── AI-signals.html                   # 📊 持仓信号分析 (275 行)
│
├── .gitignore                        # Git 忽略规则
│
└── backend/
    ├── main.py                       # FastAPI 路由中枢 — 11 个 API 端点 (335 行)
    ├── database.py                   # 股票数据库 — 350+ 只标的元数据 (388 行)
    ├── quotes.py                     # 实时行情引擎 — 新浪财经数据源 + 5 分钟缓存 (146 行)
    ├── holdings.py                   # 持仓持久化 — JSON 读写 + Pydantic 模型 (50 行)
    ├── signal_analysis.py            # 买卖点信号计算引擎 — 6 种技术信号 (327 行)
    ├── backtest.py                   # 历史回测引擎 — 参数扫描 + 统计显著性 (601 行)
    ├── requirements.txt              # Python 依赖 (5 个包)
    ├── start.bat                     # Windows 一键启动脚本
    └── data/                         # 持仓数据目录 (JSON 文件, gitignored)
        ├── holdings_us.json
        ├── holdings_cn.json
        └── holdings_hk.json
```

---

## 3. 架构总览

```
┌─────────────────────────────────────────────────────────────────────┐
│                         浏览器 (file://)                             │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐                │
│  │ AI-catalog   │ │ AI-portfolio │ │ AI-signals   │                │
│  │  .html       │ │  -us/cn/hk   │ │  .html       │                │
│  │  (2,724行)   │ │  (402-509行) │ │  (275/481行) │                │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────┘                │
│         │                │                │                         │
│         │         localStorage             │                         │
│         │   (持仓 / 总投入 / 市值历史)       │                         │
│         └────────────────┬────────────────┘                         │
│                          │ HTTP (CORS)                              │
└──────────────────────────┼──────────────────────────────────────────┘
                           │
              ┌────────────┴────────────┐
              │   FastAPI Backend       │
              │   127.0.0.1:8765        │
              │                         │
              │  ┌──────────────────┐   │
              │  │ main.py          │   │
              │  │ 路由中枢 / 11 API │   │
              │  └───┬──────┬───────┘   │
              │      │      │           │
              │  ┌───┴──┐ ┌─┴────────┐ │
              │  │quotes│ │signal_    │ │
              │  │.py   │ │analysis.py│ │
              │  └──┬───┘ └────┬──────┘ │
              │     │          │        │
              │  ┌──┴──────────┴──┐     │
              │  │ database.py    │     │
              │  │ holdings.py    │     │
              │  └────────────────┘     │
              └────────────┬────────────┘
                           │ curl subprocess
              ┌────────────┴────────────┐
              │    外部数据源            │
              │  ┌──────────────────┐   │
              │  │ 新浪财经 API      │   │
              │  │ hq.sinajs.cn     │   │
              │  │ quotes.sina.cn   │   │
              │  └──────────────────┘   │
              │  ┌──────────────────┐   │
              │  │ NASDAQ Free API  │   │
              │  │ api.nasdaq.com   │   │
              │  └──────────────────┘   │
              └─────────────────────────┘
```

### 关键设计决策

| 决策 | 原因 |
|------|------|
| **curl subprocess 而非 urllib/requests** | Python SSL 库与新浪财经接口不兼容，curl 是唯一稳定的网络访问方式 |
| **纯 HTML 单文件应用 (非 React/Vue)** | 零构建工具依赖，`file://` 协议即可打开，降低环境门槛 |
| **localStorage 双重持久化** | 前端 localStorage 提供即时读写 + 后端 JSON 文件作为持久化备份 |
| **5 分钟 TTL 内存缓存** | 平衡行情实时性与新浪 API 请求频率限制 |
| **CORS 全开** | 前端 `file://` origin 与后端 `127.0.0.1:8765` 跨域，`allow_origins=["*"]` |

---

## 4. 前端架构

### 4.1 主页面 — AI-catalog.html (2,724 行)

功能最复杂的页面，分为上下两大部分：

**上半部分 — 投资机会全景图：**
- 10 大板块分类展示，每个板块包含美股 + A 股双列表格
- 每行显示：代码、名称、实时价、涨跌幅、市值、PE、投资逻辑标签
- **点击任意行**弹出 K 线蜡烛图模态窗 (Canvas 绘制)，支持 3M/6M/1Y 周期切换
- 顶部导航栏提供 US / CN / HK 持仓管理页面快捷入口

**下半部分 — 综合仪表板 (深色主题独立面板)：**
- **Summary Cards**: 持仓总市值 / 总成本 / 未实现盈亏 / 现金占比 / 实时汇率
- **成本管理**: 手动输入累计总投入金额，自动计算累计总盈亏
- **投资分布饼状图**: Canvas 环形图，10 板块按颜色分块 + 百分比标注
- **板块配置柱状图**: 横向柱状图，按持仓市值降序排列
- **前十大持仓表格**: 代码 / 市场 / 市值 / 占比
- **市场分布柱状图**: 美股 vs A 股 vs 港股
- **市值走势折线图**: Canvas 绘制，支持 1M/3M/6M/1Y/2Y/All 周期切换，每日自动落盘 localStorage (最多保留 5 年历史)
- **信号分析面板**: 持仓买卖点批量扫描结果展示
- **AI 分析面板**: Markdown 渲染的四维度投资分析 (估值/板块/风险/操作建议)

**关键 JS 函数：**

| 函数 | 行号 (约) | 功能 |
|------|-----------|------|
| `attachRowAttrs()` | 1637 | 遍历所有表格行，附加 `data-ticker` / `data-market` / `data-name` 属性 |
| `openChart()` | 1672 | 发起 K 线 API 请求，打开图表模态窗 |
| `drawChart(klines)` | 1718 | Canvas 绘制蜡烛图 + 成交量柱状图 + 均线叠加 |
| `refreshDashboard()` | 1915 | 一键更新全部持仓数据并刷新所有图表 |
| `drawPieChart()` | 2178 | Canvas 环形饼状图 (10 板块颜色映射) |
| `drawBarChart()` | ~2250 | Canvas 横向柱状图 |
| `saveDailySnapshot()` | 2307 | 每日市值快照写入 localStorage |
| `drawValueHistoryChart()` | 2335 | 市值走势折线图 (含自愈式缺失数据回填) |
| `refreshCatalogPrices()` | 2645 | 批量拉取实时价格更新全景图表格 |

### 4.2 持仓管理页面 — AI-portfolio-{market}.html

三个市场 (US/CN/HK) 共享相同的架构模式：

**功能矩阵：**
- 顶部汇总栏：总市值 / 总成本 / 总盈亏 / 盈亏百分比
- 板块配置横向柱状图 (Canvas)
- 持仓表格按板块分组，含：代码 / 名称 / 股数 / 均价 / 现价 / 市值 / 盈亏 / 盈亏%
- **模态弹窗** 添加/编辑持仓：搜索框自动补全 (300ms 防抖 + 键盘导航)，选中后自动填入名称、实时价、板块分类
- CSV 导出功能
- 一键重置 (清空持仓)
- **双重持久化**: `localStorage` (即时) + `POST /api/holdings/{market}` (持久备份)
- 首次访问如 localStorage 为空，自动从后端 JSON 拉取

**数据流：**
```
用户操作 → localStorage.setItem() → renderAll() 刷新 UI
                                      ↓
                               apiSave() → POST /api/holdings/{market}
```

### 4.3 信号扫描页面

**AI-catalog-signals.html** (481 行) — 全景扫描：
- 扫描数据库中全部 210+ 只标的
- 分批处理 (每批 30 只，间隔 500ms)，避免 API 过载
- 按板块分组展示结果，仅显示触发了信号的标的
- 首次扫描约 2-4 分钟，后续利用行情缓存加速

**AI-signals.html** (275 行) — 持仓聚焦扫描：
- 仅扫描当前持仓 (美股 + A 股 + 港股)
- 内置 `simpleMarkdown()` 渲染器：支持标题 / 粗体 / 斜体 / 表格 / 代码块 / 引用 / 列表
- 信号结果按买卖方向分色展示

---

## 5. 后端架构

### 5.1 模块职责

```
main.py (335 行)
├── 导入依赖: FastAPI, CORS, 所有子模块
├── 创建 app = FastAPI()
├── 配置 CORS (allow_origins=["*"])
├── 定义 11 个 API 路由
└── __main__: uvicorn.run(app, host="127.0.0.1", port=8765)

database.py (388 行)
├── US_STOCKS  dict — 100+ 只美股 (ticker → {name, sector})
├── CN_STOCKS  dict — 100+ 只 A 股 (code → {name, sector, market})
└── HK_STOCKS  dict — 80+ 只港股 (code → {name, sector})

quotes.py (146 行)
├── sina_fetch()          — curl 调用新浪财经批量行情接口
├── fetch_us_quote()      — 单只美股行情 (含缓存)
├── fetch_cn_quote()      — 单只 A 股行情 (含缓存)
├── fetch_hk_quote()      — 单只港股行情 (含缓存)
├── _cache_get() / _cache_set()  — 5 分钟 TTL 内存缓存
└── 缓存淘汰: >500 条时清理过期条目

holdings.py (50 行)
├── load_holdings() / save_holdings()  — JSON 文件读写
└── Pydantic 模型: Holding, HoldingList, AIAnalysisRequest

signal_analysis.py (327 行)
├── fetch_kline()         — K 线数据拉取 (新浪 A 股 / NASDAQ 美股 / 新浪回退)
├── _us_kline_fallback()  — 美股 K 线新浪回退 (含 52 周高低)
├── compute_signals()     — 6 种量化技术信号计算引擎
└── run_signal_analysis() — 批量信号分析编排

backtest.py (601 行) — 离线工具
├── fetch_kline_history()   — A 股 500 天历史数据
├── fetch_us_kline_history()— 美股 2 年历史数据 (NASDAQ API)
├── detect_signals()        — 逐日信号检测 (无前瞻偏差)
├── backtest_stock()        — 单只标的回测 (1/3/5/10/20 日前向收益)
├── sweep_parameter()       — 参数扫描优化
└── summarize()             — 胜率 / 均收统计
```

### 5.2 完整 API 参考

| 方法 | 路由 | 参数 | 返回 | 说明 |
|------|------|------|------|------|
| `GET` | `/api/search` | `q`, `market` (us/cn/hk) | `[{ticker, name, sector, market}]` | 本地数据库搜索 (≤15条)，不足时在线补全 |
| `GET` | `/api/quote` | `ticker`, `market` | `{ticker, name, price, prev_close, currency, market}` | 单只实时报价 (含 5 分钟缓存) |
| `POST` | `/api/quotes/batch` | `{tickers: [], market}` | `[{ticker, name, price, ...}]` | 批量报价，优先命中缓存 |
| `GET` | `/api/holdings/{market}` | `market` (us/cn/hk) | `[{id, name, ticker, category, shares, avgCost, ...}]` | 读取持仓 JSON |
| `POST` | `/api/holdings/{market}` | `{holdings: [Holding]}` | `{status, count}` | 保存持仓 JSON |
| `GET` | `/api/health` | — | `{status, timestamp}` | 健康检查 |
| `GET` | `/api/exchange-rate` | — | `{pair, rate, timestamp}` | USD/CNY 汇率 (新浪 `fx_susdcny`) |
| `GET` | `/api/exchange-rate/hkd` | — | `{pair, rate, timestamp}` | HKD/CNY 汇率 (新浪 `fx_shkdcny`) |
| `POST` | `/api/signal-analysis` | `{tickers: [{ticker, name, market}]}` | `{signals: [], totalStocks, stocksWithSignals}` | 批量技术信号分析 (拉 K 线 + 计算信号) |
| `GET` | `/api/kline` | `ticker`, `market`, `days` (≤365) | `{ticker, market, count, klines: [{day, open, high, low, close, volume}]}` | 历史 K 线 (蜡烛图数据源) |
| `POST` | `/api/portfolio-history-backfill` | `{days}` (≤60) | `{snapshots: [{date, value}], fx_rate}` | 历史市值回填 (对齐多标的不等长 K 线) |

---

## 6. 数据源详解

### 6.1 行情数据

| 数据 | 来源 | URL 模板 | 解析方式 |
|------|------|----------|----------|
| 美股实时行情 | 新浪财经 | `https://hq.sinajs.cn/list=gb_{ticker}` | var 字符串分割, field[1]=现价, field[0]=名称 |
| A 股实时行情 | 新浪财经 | `https://hq.sinajs.cn/list=sh{code}` 或 `sz{code}` | field[3]=现价, field[2]=昨收, field[0]=名称 |
| 港股实时行情 | 新浪财经 | `https://hq.sinajs.cn/list=rt_hk{code}` | field[6]=现价, field[3]=昨收, field[1]=中文名 |
| 美股 K 线 (主要) | NASDAQ Free API | `https://api.nasdaq.com/api/quote/{ticker}/historical` | JSON `data.tradesTable.rows`，反转后 oldest→newest |
| 美股 K 线 (回退) | 新浪财经 | `https://hq.sinajs.cn/list=gb_{ticker}` | 仅 2 天数据 + 52 周高低上下文 |
| A 股 K 线 | 新浪财经 | `https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketData.getKLineData` | JSON 数组, scale=240 (日线) |
| USD/CNY 汇率 | 新浪财经 | `https://hq.sinajs.cn/list=fx_susdcny` | field[1]=汇率 |
| HKD/CNY 汇率 | 新浪财经 | `https://hq.sinajs.cn/list=fx_shkdcny` | field[1]=汇率 |

### 6.2 新浪财经接口字段映射

**A 股 (`sh{code}` / `sz{code}`):**
```
索引: 0=名称, 1=今开, 2=昨收, 3=现价, 4=最高, 5=最低, 6=日期, 8=成交量(手), 9=成交额
```

**美股 (`gb_{ticker}`):**
```
索引: 0=名称, 1=现价, 2=涨跌幅%, 5=昨收, 6=今日最高, 7=今日最低, 8=52周高, 9=52周低, 10=成交量, 11=均量
```

**港股 (`rt_hk{code}`):**
```
索引: 0=英文名, 1=中文名, 2=今开, 3=昨收, 4=最高, 5=最低, 6=现价
```

### 6.3 请求头要求

新浪财经所有接口均需要 `Referer: https://finance.sina.com.cn` 请求头，否则返回空数据。

---

## 7. 信号系统详解

### 7.1 六大技术信号

信号计算引擎 (`signal_analysis.py` 的 `compute_signals()`) 基于 60 日 K 线数据，纯量价关系分析：

**卖出信号：**

| 代码 | 名称 | 触发条件 | 严重度 | 参数阈值 |
|------|------|----------|--------|----------|
| **S2** | 高位放量滞涨 | 距 60 日高点 ≤10% + 成交量 >20 日均量 2 倍 + 收盘未突破前高 | 🔴 High | `near_high=10`, `vol_spike=2.0` |
| **S1** | 连续放量加速上涨 | ≥4 天连阳 + 量能递增 + 累计涨幅 >5% | 🟡 Medium | `cons_up=4`, `accel=0.05` |
| **S3** | 连续阴跌无止跌 | ≥4 天连阴 + 当日未出现十字星/锤子线止跌形态 | 🔴 High | `cons_down=4` |

**买入信号：**

| 代码 | 名称 | 触发条件 | 严重度 | 参数阈值 |
|------|------|----------|--------|----------|
| **B1** | 低位缩量筑底 | 距 60 日低点 ≤8% + 5 日均量 <20 日均量 70% + 5 日振幅 <8% | 🟢 High | `near_low=8`, `vol_shrink=0.7`, `range=8` |
| **B3** | 缩量涨停 | 涨幅 ≥9.5% (A 股) / 15% (美股) + 成交量 <昨日 90% | 🟢 High | `limit_up=9.5/15`, `vol_ratio=0.9` |
| **B4** | 放量突破压力位 | 距 20 日高点 ≤3% + 成交量 >20 日均量 1.5 倍 + 当日涨幅 ≥2% | 🟢 High | `near_high20=3%`, `vol_breakout=1.5`, `surge=2%` |

### 7.2 信号计算流程

```
POST /api/signal-analysis {tickers: [{ticker, name, market}]}
  │
  ├─→ run_signal_analysis()
  │     │
  │     ├─→ for each ticker:
  │     │     ├─→ fetch_kline(market, ticker, days=60)
  │     │     │     ├─ A 股: 新浪 JSON API (quotes.sina.cn)
  │     │     │     ├─ 美股: NASDAQ API → 新浪退路
  │     │     │     └─ 返回 [{day, open, high, low, close, volume}]
  │     │     │
  │     │     └─→ compute_signals(klines, name, ticker, market)
  │     │           ├─ 提取 60 日高低 / 20 日高低 / 均量
  │     │           ├─ 逐条检测 6 种信号阈值
  │     │           └─ 返回 {signals: [], details: {指标值}}
  │     │
  │     └─→ 汇总: {signals: [...], totalStocks, stocksWithSignals}
```

### 7.3 信号数据结构

```json
{
  "ticker": "688256",
  "name": "寒武纪",
  "market": "cn",
  "signals": [
    {
      "type": "sell",
      "code": "S1",
      "name": "连续放量加速上涨",
      "desc": "连涨4天+量能递增+加速，乖离率偏大，建议分批减仓锁定利润",
      "severity": "medium"
    }
  ],
  "details": {
    "lastClose": 235.50, "prevClose": 221.30, "changePct": 6.41,
    "high60": 258.00, "low60": 168.00,
    "fromHigh60": -8.7, "fromLow60": 40.2,
    "volMa5": 28400000, "volMa20": 22100000, "lastVol": 45200000
  },
  "klines": 60
}
```

---

## 8. 回测引擎

`backtest.py` 是一个**离线命令行工具**，不通过 API 暴露。用于验证信号参数的有效性。

### 8.1 五阶段回测流程

```
阶段 1: 数据收集
  ├─ 10 只 A 股 × 500 天 (新浪财经)
  └─ 10 只美股 × 2 年 (NASDAQ API)

阶段 2: 逐日扫描
  ├─ 对每只标的，从第 60 天开始逐日运行 detect_signals()
  └─ 记录每次信号触发的日期/价位

阶段 3: 前向收益统计
  ├─ 对每个信号，计算 1/3/5/10/20 日前向收益
  ├─ 卖出信号: 收益反转 (价格下跌 = 胜)
  ├─ 买入信号: 收益保持 (价格上涨 = 胜)
  └─ 输出: 次数 / 各周期胜率 / 各周期均收

阶段 4: 参数扫描优化
  ├─ 对关键参数遍历候选值
  ├─ 统计每个参数值的信号次数和 5 日胜率
  └─ 选最优值 (胜率 × min(交易次数, 100) 加权)

阶段 5: 优化建议
  └─ 对比当前参数 vs 最优参数，建议调整
```

### 8.2 参数扫描范围

| 参数 | 信号 | 扫描范围 | 当前值 |
|------|------|----------|--------|
| `s2_near_high` | S2 高位放量滞涨 | 3, 5, 7, 10 | 5 |
| `b1_near_low` | B1 低位缩量筑底 | 5, 8, 10, 12, 15 | 10 |
| `b1_vol_shrink` | B1 量缩比例 | 0.5, 0.6, 0.7, 0.8 | 0.7 |
| `s1_cons_up` | S1 连涨天数 | 2, 3, 4, 5 | 3 |
| `b4_vol_breakout` | B4 突破量比 | 1.2, 1.5, 2.0, 2.5 | 1.5 |

### 8.3 关键约束

- **无前瞻偏差 (No Look-ahead Bias):** `detect_signals()` 仅使用 `klines[:idx+1]` 的数据
- **最小数据需求:** 120 天 (标的) / 10 次 (参数扫描) — 低于阈值则跳过
- **运行耗时:** ~5-10 分钟 (20 只标的 × 500 天 × 6 信号)

---

## 9. 缓存策略

### 9.1 行情缓存

```
_quote_cache: dict[(market, ticker_str), {data, ts}]
  │
  ├─ TTL: 300 秒 (5 分钟)
  ├─ 淘汰: >500 条时清除所有过期条目
  └─ 命中: 跳过 curl 调用, 直接返回缓存数据
```

缓存贯穿整个行情访问链路：
- `fetch_us_quote()` / `fetch_cn_quote()` / `fetch_hk_quote()` — 单只查询优先读缓存
- `batch_quotes()` — 先分拣缓存命中和未命中，仅对未命中发起 curl
- 汇率缓存 — 同样使用 `_cache_get/set`，TTL 1 小时

### 9.2 K 线数据

**不缓存**。每次请求直接拉取远程数据，确保信号分析使用最新价格。

---

## 10. K 线图表

### 10.1 渲染技术

- **Canvas 2D API** 手绘，无第三方图表库依赖
- **蜡烛图**: 阴线 (收盘<开盘) 绿色实心 / 阳线红色实心，含上下影线
- **成交量**: 底部柱状图，颜色与对应蜡烛一致
- **MA5 均线**: 黄色折线叠加在蜡烛图上
- **Tooltip**: 悬停显示 O/H/L/C/V 具体数值

### 10.2 交互

- 点击全景图任意标的行 → 弹出模态窗
- 周期切换: 3 个月 / 6 个月 / 1 年
- `days` 参数: 后端限制 ≤365 个交易日

---

## 11. 数据持久化

### 11.1 前端 (localStorage 键值)

| Key | 类型 | 内容 |
|-----|------|------|
| `ai-portfolio-us` | JSON String | 美股持仓数组 |
| `ai-portfolio-cn` | JSON String | A 股持仓数组 |
| `ai-portfolio-hk` | JSON String | 港股持仓数组 |
| `ai-portfolio-total-capital` | Float String | 累计总投入 (RMB) |
| `ai-portfolio-value-history` | JSON String | 每日市值快照 `[{date, value}]`，最多 5 年 |

### 11.2 后端 (JSON 文件)

```
backend/data/
├── holdings_us.json   ← 由 POST /api/holdings/us 写入
├── holdings_cn.json   ← 由 POST /api/holdings/cn 写入
└── holdings_hk.json   ← 由 POST /api/holdings/hk 写入
```

写入时机：前端每次 `localStorage.setItem()` 后同步调 `apiSave()` → `POST /api/holdings/{market}`。

---

## 12. 板块分类体系

| 序号 | 板块 | 标识 | color | 美股 | A 股 | 港股 | 子板块 |
|------|------|------|-------|------|------|------|--------|
| ① | 算 | compute | `#e74c3c` | 42 | 30 | 8 | 芯片设计 / 制造设备封装 / 服务器整机 / PCB 载板 / EDA 量子 |
| ② | 存 | memory | `#f39c12` | 4 | 8 | 1 | HBM / DRAM / NAND |
| ③ | 电 | power | `#27ae60` | 12 | 16 | 7 | 核电电网 / 服务器电源 UPS / AI 数据中心托管 |
| ④ | 散热 | cooling | `#3498db` | 3 | 7 | 1 | 液冷 / 温控 |
| ⑤ | 互联 | interconnect | `#8b5cf6` | 10 | 22 | 6 | 光互联 / 光纤光缆 / 交换机芯片 / 高速铜缆 |
| ⑥ | 云 | cloud | `#06b6d4` | 16 | 8 | 15 | 云计算平台 / 企业 AI 软件 |
| ⑦ | 物理AI | physical | `#f97316` | 5 | 7 | 8 | 机器人 / 自动驾驶 |
| ⑧ | ETF | etf | `#eab308` | 24 | 15 | 9 | 宽基 / 行业 / 杠杆 / 反向 |
| ⑨ | 上游 | upstream | `#14b8a6` | 10 | 26 | 7 | 铜稀土 / 锂电材料 / 储能 |
| ⑩ | 其他 | other | `#6b7280` | 14 | 1 | 8 | 消费科技 / 金融科技 / 互联网 |

---

## 13. 启动与部署

### 开发环境

```bash
# 1. 安装依赖
cd backend
pip install fastapi uvicorn yfinance akshare pandas

# 2. 启动后端
python main.py
# 服务运行于 http://127.0.0.1:8765
# API 文档自动生成: http://127.0.0.1:8765/docs

# 3. 打开前端 (任选其一)
# 直接双击或用浏览器打开:
#   AI-catalog.html         — 主页面
#   AI-catalog-signals.html — 全景信号扫描
#   AI-signals.html         — 持仓信号分析
```

### Windows 用户

双击 `backend/start.bat` 一键启动（自动安装依赖 + 启动服务）。

### 环境要求

- Python ≥ 3.9
- curl (命令行可用)
- 网络可访问 `hq.sinajs.cn` / `quotes.sina.cn` / `api.nasdaq.com`

### 端口占用处理

```bash
# 查看 8765 端口占用
netstat -ano | findstr :8765

# 关闭占用进程 (Windows)
taskkill /F /PID <PID>

# 关闭所有 Python 进程
taskkill /F /IM python.exe
```

---

## 14. 设计模式与最佳实践

| 模式 | 应用 |
|------|------|
| **Subprocess Bridge** | 所有网络访问通过 `subprocess.run(['curl', ...])` 而非 Python 网络库，解决 SSL 兼容问题 |
| **Cache-Aside** | 行情查询先检查缓存，未命中再发起远程调用 |
| **Graceful Degradation** | 美股 K 线 NASDAQ API 失败 → 自动回退新浪 2 日数据；在线搜索失败 → 仅返回本地结果 |
| **Double Persistence** | 前端数据同时写入 localStorage 和后端 JSON 文件 |
| **Self-Healing** | 市值走势图首次加载时自动调用 `/api/portfolio-history-backfill` 回填历史数据 |
| **Pydantic Validation** | 持仓数据通过 `Holding` / `HoldingList` 模型校验 |
| **Stateless Backend** | 后端无用户状态、无 Session，所有状态由前端 localStorage 和后端 JSON 文件持久化 |
