"""
AI Portfolio Backend — FastAPI route hub.
Modules: database, quotes, holdings, signal_analysis
"""
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import json, time, os, logging

from database import US_STOCKS, CN_STOCKS, HK_STOCKS
from quotes import sina_fetch, fetch_us_quote, fetch_cn_quote, fetch_hk_quote, _cache_get, _cache_set
from holdings import DATA_DIR, load_holdings, save_holdings, Holding, HoldingList, AIAnalysisRequest
from signal_analysis import run_signal_analysis, fetch_kline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Portfolio Backend")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ============================================================
# API ROUTES
# ============================================================

@app.get("/api/search")
def search_stocks(q: str = Query(min_length=1), market: str = Query("us", pattern="^(us|cn|hk)$")):
    """Search stocks by ticker or name. Local DB first, then online lookup."""
    ql = q.strip().lower()
    results = []
    if market == "hk":
        db = HK_STOCKS
    elif market == "cn":
        db = CN_STOCKS
    else:
        db = US_STOCKS

    for ticker, info in db.items():
        if ql in ticker.lower() or ql in info["name"].lower():
            results.append({
                "ticker": ticker, "name": info["name"],
                "sector": info.get("sector", "other"), "market": market,
            })
        if len(results) >= 15:
            break

    results.sort(key=lambda r: (0 if r["ticker"].lower() == ql else 1, r["ticker"]))

    if len(results) < 3:
        online = _search_online(q, market)
        existing = {r["ticker"] for r in results}
        for item in online:
            if item["ticker"] not in existing:
                results.append(item)
                existing.add(item["ticker"])
            if len(results) >= 15:
                break

    return results


def _search_online(q: str, market: str) -> list:
    results = []
    q_upper = q.strip().upper()
    try:
        if market == "us":
            data = sina_fetch('us', [q_upper])
            info = data.get(q_upper, {})
            if info.get('price'):
                results.append({"ticker": q_upper, "name": info.get('name', q_upper), "sector": "other", "market": "us"})
        elif market == "hk":
            data = sina_fetch('hk', [q])
            info = data.get(q, {})
            if info.get('price'):
                results.append({"ticker": q, "name": info.get('name', q), "sector": "other", "market": "hk"})
        else:
            data = sina_fetch('cn', [q])
            info = data.get(q, {})
            if info.get('price'):
                results.append({"ticker": q, "name": info.get('name', q), "sector": "other", "market": "cn"})
    except Exception as e:
        logger.warning(f"Online search failed for {q}: {e}")
    return results[:10]


@app.get("/api/quote")
def get_quote(ticker: str = Query(min_length=1), market: str = Query("us", pattern="^(us|cn|hk)$")):
    if market == "us":
        return fetch_us_quote(ticker.upper(), US_STOCKS)
    elif market == "hk":
        return fetch_hk_quote(ticker, HK_STOCKS)
    else:
        return fetch_cn_quote(ticker, CN_STOCKS)


@app.post("/api/quotes/batch")
def batch_quotes(body: dict):
    tickers = body.get("tickers", [])
    market = body.get("market", "us")
    if not tickers:
        return []

    # Check cache first, only fetch uncached tickers
    results = []
    uncached = []
    for t in tickers:
        key = t.upper() if market == 'us' else t
        cached = _cache_get(market, key)
        if cached:
            results.append(cached)
        else:
            uncached.append(t)

    if uncached:
        data = sina_fetch(market, uncached)
        for t in uncached:
            key = t.upper() if market == 'us' else t
            info = data.get(key, {})
            if market == 'us':
                db = US_STOCKS
            elif market == 'hk':
                db = HK_STOCKS
            else:
                db = CN_STOCKS
            name = db.get(key, {}).get('name', t)
            currency = "USD" if market == 'us' else ("HKD" if market == 'hk' else "CNY")
            result = {
                "ticker": key,
                "name": info.get('name') or name,
                "price": info.get('price'),
                "prev_close": info.get('prev_close'),
                "currency": currency,
                "market": market, "source": "sina",
            }
            if result.get('price'):
                _cache_set(market, key, result)
            results.append(result)

    return results


@app.get("/api/holdings/{market}")
def get_holdings(market: str):
    return load_holdings(market)


@app.post("/api/holdings/{market}")
def set_holdings(market: str, body: HoldingList):
    data = [h.dict() for h in body.holdings]
    save_holdings(market, data)
    return {"status": "ok", "count": len(data)}


@app.get("/api/health")
def health():
    return {"status": "ok", "timestamp": time.time()}


@app.get("/api/exchange-rate")
def exchange_rate():
    """Get USD/CNY exchange rate from Sina forex API."""
    import subprocess
    try:
        result = subprocess.run(
            ['curl', '-s', '--max-time', '5',
             'https://hq.sinajs.cn/list=fx_susdcny',
             '-H', 'Referer: https://finance.sina.com.cn'],
            capture_output=True, text=True, timeout=8,
        )
        if result.returncode != 0:
            raise Exception("curl failed")
        line = result.stdout.strip()
        data = line.split('"')[1] if '"' in line else ''
        fields = data.split(',')
        rate = float(fields[1]) if len(fields) > 1 else None
        return {"pair": "USD/CNY", "rate": rate, "timestamp": time.time()}
    except Exception as e:
        logger.warning(f"Exchange rate fetch failed: {e}")
        return {"pair": "USD/CNY", "rate": None, "error": str(e)[:100]}


@app.get("/api/exchange-rate/hkd")
def exchange_rate_hkd():
    """Get HKD/CNY exchange rate from Sina forex API."""
    import subprocess
    try:
        result = subprocess.run(
            ['curl', '-s', '--max-time', '5',
             'https://hq.sinajs.cn/list=fx_shkdcny',
             '-H', 'Referer: https://finance.sina.com.cn'],
            capture_output=True, text=True, timeout=8,
        )
        if result.returncode != 0:
            raise Exception("curl failed")
        line = result.stdout.strip()
        data = line.split('"')[1] if '"' in line else ''
        fields = data.split(',')
        rate = float(fields[1]) if len(fields) > 1 else None
        return {"pair": "HKD/CNY", "rate": rate, "timestamp": time.time()}
    except Exception as e:
        logger.warning(f"HKD exchange rate fetch failed: {e}")
        return {"pair": "HKD/CNY", "rate": None, "error": str(e)[:100]}


@app.post("/api/signal-analysis")
def signal_analysis(body: dict):
    """Quantitative buy/sell signal analysis based on k-line technical indicators."""
    return run_signal_analysis(
        tickers=body.get("tickers", []),
        data_dir=DATA_DIR,
    )


@app.get("/api/kline")
def get_kline(ticker: str = Query(...), market: str = Query(...), days: int = Query(250)):
    """Return historical K-line data for charting. Max ~250 trading days (~1 year)."""
    if market not in ('us', 'cn', 'hk'):
        raise HTTPException(400, "market must be us, cn, or hk")
    allowed = min(days, 365)
    try:
        klines = fetch_kline(market, ticker.strip(), days=allowed)
    except Exception as e:
        logger.error(f"kline fetch error {ticker}/{market}: {e}")
        raise HTTPException(502, f"Failed to fetch kline: {e}")
    if not klines:
        raise HTTPException(404, f"No kline data for {ticker}")
    return {"ticker": ticker.upper(), "market": market, "count": len(klines), "klines": klines}


@app.post("/api/portfolio-history-backfill")
def portfolio_history_backfill(body: dict):
    """
    Backfill portfolio value history for the past N calendar days.
    Reads all holdings, fetches K-line data, aligns by date,
    and returns daily total-value snapshots in RMB.
    """
    days = min(body.get("days", 15), 60)
    try:
        us_holdings = load_holdings("us")
        cn_holdings = load_holdings("cn")
        hk_holdings = load_holdings("hk")
    except Exception as e:
        raise HTTPException(500, f"Failed to load holdings: {e}")

    # Exchange rate (use cached or fallback)
    fx_rate = 7.25
    hkd_cny = 0.93
    try:
        from quotes import _cache_get
        cached_fx = _cache_get("fx", "usdcny")
        if cached_fx and time.time() - cached_fx.get("ts", 0) < 3600:
            fx_rate = cached_fx.get("rate", 7.25)
    except Exception:
        pass
    try:
        from quotes import _cache_get
        cached_hk = _cache_get("fx", "hkdcny")
        if cached_hk and time.time() - cached_hk.get("ts", 0) < 3600:
            hkd_cny = cached_hk.get("rate", 0.93)
    except Exception:
        pass

    # Collect kline data for each holding, skip cash
    holdings_data = []
    all_dates = set()

    for h in us_holdings:
        if h.get("category") == "cash" or h.get("ticker") == "cash":
            continue
        ticker = h.get("ticker", "").strip()
        shares = float(h.get("shares", 0))
        if not ticker or shares <= 0:
            continue
        klines = fetch_kline("us", ticker, days=days)
        if not klines:
            continue
        price_map = {k["day"]: k["close"] for k in klines if k.get("close")}
        all_dates.update(price_map.keys())
        holdings_data.append({"ticker": ticker, "market": "us", "shares": shares, "prices": price_map, "fx": fx_rate})

    for h in cn_holdings:
        if h.get("category") == "cash" or h.get("ticker") == "cash":
            continue
        ticker = h.get("ticker", "").strip()
        shares = float(h.get("shares", 0))
        if not ticker or shares <= 0:
            continue
        klines = fetch_kline("cn", ticker, days=days)
        if not klines:
            continue
        price_map = {k["day"]: k["close"] for k in klines if k.get("close")}
        all_dates.update(price_map.keys())
        holdings_data.append({"ticker": ticker, "market": "cn", "shares": shares, "prices": price_map, "fx": 1.0})

    for h in hk_holdings:
        if h.get("category") == "cash" or h.get("ticker") == "cash":
            continue
        ticker = h.get("ticker", "").strip()
        shares = float(h.get("shares", 0))
        if not ticker or shares <= 0:
            continue
        klines = fetch_kline("hk", ticker, days=days)
        if not klines:
            continue
        price_map = {k["day"]: k["close"] for k in klines if k.get("close")}
        all_dates.update(price_map.keys())
        holdings_data.append({"ticker": ticker, "market": "hk", "shares": shares, "prices": price_map, "fx": hkd_cny})

    if not holdings_data:
        raise HTTPException(404, "No holdings with valid kline data found")

    # Build daily snapshots
    snapshots = []
    for date_str in sorted(all_dates):
        total_value = 0.0
        for hd in holdings_data:
            price = hd["prices"].get(date_str)
            if price and price > 0:
                total_value += hd["shares"] * price * hd["fx"]
        if total_value > 0:
            snapshots.append({"date": date_str, "value": round(total_value, 2)})

    # Return last N trading days (skip weekends/holidays without data)
    snapshots = snapshots[-days:]

    return {
        "count": len(snapshots),
        "fx_rate": fx_rate,
        "hkd_cny": hkd_cny,
        "holdings_count": len(holdings_data),
        "snapshots": snapshots,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="info")
