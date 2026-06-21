# AI Portfolio — Investment Research Toolkit

AI 基础设施投资研究工具集，覆盖 **210+ 只标的**（美股 100+ / A股 100+ / 港股 80+），提供从全景研究 → 持仓管理 → 信号扫描 → AI 分析 → 走势跟踪的完整投资研究闭环。

## Architecture

```
Portfolio/
├── AI-catalog.html             # 主页面 — 投资机会全景图
├── AI-catalog-signals.html     # 全景买卖点扫描
├── AI-portfolio-us.html        # 美股持仓管理
├── AI-portfolio-cn.html        # A股持仓管理
├── AI-portfolio-hk.html        # 港股持仓管理
├── AI-signals.html             # 持仓信号分析
├── README.md
├── PROJECT_STATUS.md
│
└── backend/
    ├── main.py                 # FastAPI 路由中枢 (port 8765)
    ├── database.py             # 股票数据库 (~350 只)
    ├── holdings.py             # 持仓 JSON 读写
    ├── quotes.py               # 实时行情 (新浪财经) + 缓存
    ├── signal_analysis.py      # 买卖点信号计算引擎
    ├── backtest.py             # 历史回测引擎
    ├── requirements.txt        # Python 依赖
    ├── start.bat               # Windows 启动脚本
    └── data/                   # 持仓数据目录
```

- **Frontend**: Pure HTML + CSS + JavaScript (single-file apps, localStorage persistence)
- **Backend**: Python FastAPI, port 8765, CORS enabled
- **Data Sources**: Sina Finance API, NASDAQ API (free)
- **AI Analysis**: Compatible with Anthropic Messages API endpoints

## Quick Start

```bash
# Install dependencies
cd backend
pip install -r requirements.txt

# Start backend server
python main.py
# Server runs at http://127.0.0.1:8765

# Open the main page in your browser
# file:///path/to/AI-catalog.html
```

## API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/api/search?q=&market=` | Stock search (local DB + online) |
| GET | `/api/quote?ticker=&market=` | Single stock quote |
| POST | `/api/quotes/batch` | Batch quotes |
| GET | `/api/holdings/{market}` | Read holdings |
| POST | `/api/holdings/{market}` | Save holdings |
| GET | `/api/health` | Health check |
| GET | `/api/exchange-rate` | USD/CNY rate |
| GET | `/api/exchange-rate/hkd` | HKD/CNY rate |
| POST | `/api/signal-analysis` | Technical signal analysis |
| GET | `/api/kline?ticker=&market=&days=` | Historical K-line data |
| POST | `/api/portfolio-history-backfill` | Portfolio value history |

## Sector Coverage

| Sector | Coverage | Sub-sectors |
|--------|----------|-------------|
| ① Compute | 39 stocks | Chip design, equipment, servers, PCB |
| ② Memory | 13 stocks | HBM, DRAM, NAND |
| ③ Power | 25 stocks | Nuclear, grid, UPS, data center |
| ④ Cooling | 12 stocks | Liquid cooling, thermal |
| ⑤ Interconnect | 24 stocks | Optical, fiber, switches, copper |
| ⑥ Cloud | 27 stocks | Cloud platforms, enterprise AI |
| ⑦ Physical AI | 13 stocks | Robotics, autonomous driving |
| ⑧ ETF | 42 stocks | Broad market, sector, leveraged |
| ⑨ Upstream | 45 stocks | Copper/rare earth, lithium, energy storage |
| ⑩ Other | 20 stocks | Consumer tech, fintech, internet |

## Signal Types

| Code | Direction | Name | Trigger |
|------|-----------|------|---------|
| S2 | 🔴 Sell | High volume near peak | Near 60d high + vol > 2x avg + no breakout |
| S1 | 🔴 Sell | Accelerating rally | 4+ consecutive up + expanding volume |
| S3 | 🔴 Sell | Persistent decline | 4+ consecutive down + no bottom pattern |
| B1 | 🟢 Buy | Low volume bottoming | Near 60d low + vol shrinking + narrow range |
| B3 | 🟢 Buy | Low volume surge | ≥9.5% gain + vol < prior day |
| B4 | 🟢 Buy | Volume breakout | Near 20d high + vol > 1.5x avg + ≥2% gain |

## Data Sources

| Data | Source | Method |
|------|--------|--------|
| US Quotes | Sina Finance `gb_*.js` | curl subprocess |
| CN Quotes | Sina Finance `sh/sz*.js` | curl subprocess |
| HK Quotes | Sina Finance `rt_hk*.js` | curl subprocess |
| US K-line | NASDAQ free API | urllib |
| CN K-line | Sina Finance JSON API | curl subprocess |
| USD/CNY Rate | Sina Finance `fx_susdcny` | curl subprocess |

## Adding Your Holdings

Edit `backend/data/holdings_{market}.json` or use the web UI to manage your positions. The files are gitignored by default — create your own after cloning.

## License

MIT
