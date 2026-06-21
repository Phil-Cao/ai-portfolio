"""Real-time stock quotes via Sina Finance API."""
import time, logging

logger = logging.getLogger(__name__)

# Quote cache (5-minute TTL)
_quote_cache = {}

def _cache_get(market: str, ticker: str):
    entry = _quote_cache.get((market, ticker))
    if entry and (time.time() - entry["ts"]) < 300:
        return entry["data"]
    return None

def _cache_set(market: str, ticker: str, data: dict):
    # Evict expired entries when cache grows beyond threshold
    if len(_quote_cache) > 500:
        now = time.time()
        stale = [(k, v) for k, v in _quote_cache.items() if now - v["ts"] >= 300]
        for k, _ in stale:
            del _quote_cache[k]
    _quote_cache[(market, ticker)] = {"data": data, "ts": time.time()}


def sina_fetch(market: str, tickers: list) -> dict:
    """Fetch real-time quotes from Sina Finance API via curl."""
    import subprocess
    if market == 'us':
        codes = ','.join(f'gb_{t.lower()}' for t in tickers)
    elif market == 'hk':
        codes = ','.join(f'rt_hk{t}' for t in tickers)
    else:
        codes = ','.join(
            f'sh{t}' if (t.startswith(('6','5','9','688'))) else f'sz{t}'
            for t in tickers
        )
    url = f'https://hq.sinajs.cn/list={codes}'
    try:
        result = subprocess.run(
            ['curl', '-s', '--max-time', '10', '-H', 'Referer: https://finance.sina.com.cn', url],
            capture_output=True, text=True, timeout=12,
        )
        if result.returncode != 0:
            return {}
        raw = result.stdout
    except Exception as e:
        logger.debug(f"Sina curl failed: {e}")
        return {}

    results = {}
    for line in raw.strip().split('\n'):
        if not line or '=""' in line:
            continue
        try:
            var_name = line.split('=')[0].replace('var hq_str_', '')
            data_str = line.split('"')[1] if '"' in line else ''
            if not data_str:
                continue
            fields = data_str.split(',')
            if market == 'us':
                ticker = var_name.replace('gb_', '').upper()
                price = float(fields[1]) if len(fields) > 1 and fields[1] else None
                name = fields[0] if fields[0] else ticker
                prev_close = None
            elif market == 'hk':
                ticker = var_name.replace('rt_hk', '')
                # HK fields: 0=EName, 1=CName, 2=Open, 3=PrevClose, 4=High, 5=Low, 6=Price
                price = float(fields[6]) if len(fields) > 6 and fields[6] else None
                name = fields[1] if len(fields) > 1 and fields[1] else (fields[0] if fields[0] else ticker)
                prev_close = float(fields[3]) if len(fields) > 3 and fields[3] else None
            else:
                ticker = var_name.replace('sh', '').replace('sz', '')
                name = fields[0] if fields[0] else ticker
                prev_close = float(fields[2]) if len(fields) > 2 and fields[2] else None
                price = float(fields[3]) if len(fields) > 3 and fields[3] else None

            results[ticker] = {
                'price': round(price, 2) if price else None,
                'prev_close': round(prev_close, 2) if prev_close else None,
                'name': name,
            }
        except (ValueError, IndexError) as e:
            logger.debug(f"Parse error: {e}")
            continue
    return results


def fetch_us_quote(ticker: str, us_stocks: dict) -> dict:
    """Get real-time quote for a single US stock."""
    # us_stocks dict passed as parameter
    cached = _cache_get("us", ticker)
    if cached:
        return cached
    name = us_stocks.get(ticker.upper(), {}).get("name", ticker.upper())
    data = sina_fetch('us', [ticker])
    info = data.get(ticker.upper(), {})
    if info.get('price'):
        result = {
            "ticker": ticker.upper(), "name": name or info.get('name', ticker.upper()),
            "price": info['price'], "prev_close": info.get('prev_close'),
            "currency": "USD", "market": "us", "source": "sina",
        }
        _cache_set("us", ticker, result)
        return result
    return {"ticker": ticker.upper(), "name": name, "price": None,
            "currency": "USD", "market": "us", "error": "quote unavailable"}


def fetch_cn_quote(ticker: str, cn_stocks: dict) -> dict:
    """Get real-time quote for a single A-share stock."""
    # cn_stocks dict passed as parameter
    cached = _cache_get("cn", ticker)
    if cached:
        return cached
    name = cn_stocks.get(ticker, {}).get("name", ticker)
    board = cn_stocks.get(ticker, {}).get("market", "")
    data = sina_fetch('cn', [ticker])
    info = data.get(ticker, {})
    if info.get('price'):
        result = {
            "ticker": ticker, "name": name or info.get('name', ticker),
            "price": info['price'], "prev_close": info.get('prev_close'),
            "currency": "CNY", "market": "cn", "board": board, "source": "sina",
        }
        _cache_set("cn", ticker, result)
        return result
    return {"ticker": ticker, "name": name, "price": None, "currency": "CNY", "market": "cn", "error": "quote unavailable"}


def fetch_hk_quote(ticker: str, hk_stocks: dict) -> dict:
    """Get real-time quote for a single HK stock."""
    cached = _cache_get("hk", ticker)
    if cached:
        return cached
    name = hk_stocks.get(ticker, {}).get("name", ticker)
    data = sina_fetch('hk', [ticker])
    info = data.get(ticker, {})
    if info.get('price'):
        result = {
            "ticker": ticker, "name": name or info.get('name', ticker),
            "price": info['price'], "prev_close": info.get('prev_close'),
            "currency": "HKD", "market": "hk", "source": "sina",
        }
        _cache_set("hk", ticker, result)
        return result
    return {"ticker": ticker, "name": name, "price": None, "currency": "HKD", "market": "hk", "error": "quote unavailable"}
