"""Buy/sell signal analysis — K-line data + quantitative computation."""
import json, os, time, logging

logger = logging.getLogger(__name__)


def fetch_kline(market: str, ticker: str, days: int = 60) -> list[dict]:
    """Fetch daily K-line data. A-share via Sina, US via yfinance with fallback."""
    import subprocess

    if market == 'cn':
        prefix = 'sh' if ticker.startswith(('6', '5', '9', '688')) else 'sz'
        url = f'https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketData.getKLineData?symbol={prefix}{ticker}&scale=240&ma=no&datalen={days}'
        try:
            result = subprocess.run(
                ['curl', '-s', '--max-time', '15', '-H', 'Referer: https://finance.sina.com.cn', url],
                capture_output=True, timeout=20
            )
            if result.returncode != 0 or not result.stdout:
                return []
            raw = result.stdout.decode('utf-8', errors='replace').strip()
            if not raw or raw.startswith('null') or raw == 'None':
                return []
            data = json.loads(raw)
            if not isinstance(data, list):
                return []
            klines = []
            for item in data:
                try:
                    klines.append({
                        'day': item.get('day', ''),
                        'open': float(item.get('open', 0)),
                        'high': float(item.get('high', 0)),
                        'low': float(item.get('low', 0)),
                        'close': float(item.get('close', 0)),
                        'volume': float(item.get('volume', 0)),
                    })
                except (ValueError, TypeError):
                    continue
            return klines
        except Exception as e:
            logger.debug(f"A-share kline failed for {ticker}: {e}")
            return []

    # ── US stocks: NASDAQ API (primary, free, no key) with Sina fallback ──
    import time as _time
    _time.sleep(0.15)  # polite

    try:
        import urllib.request, ssl
        from datetime import datetime as dt, timedelta as td
        ctx = ssl.create_default_context()
        today = dt.now().strftime('%Y-%m-%d')
        limit = days + 30  # extra buffer
        from_date = (dt.now() - td(days=days + 30)).strftime('%Y-%m-%d')
        url = f'https://api.nasdaq.com/api/quote/{ticker.upper()}/historical?assetclass=stocks&fromdate={from_date}&limit={limit}&todate={today}'
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
            'Accept': 'application/json',
            'Origin': 'https://www.nasdaq.com',
            'Referer': 'https://www.nasdaq.com/',
        })
        resp = urllib.request.urlopen(req, context=ctx, timeout=15)
        data = json.loads(resp.read().decode('utf-8'))
        rows = data.get('data', {}).get('tradesTable', {}).get('rows', [])
        if rows and len(rows) >= 10:
            klines = []
            for row in reversed(rows):  # newest first -> oldest first
                try:
                    date_str = row.get('date', '')
                    parts = date_str.split('/')
                    if len(parts) != 3:
                        continue
                    day = f'{parts[2]}-{parts[0].zfill(2)}-{parts[1].zfill(2)}'
                    close_val = float(row.get('close', '0').replace('$', '').replace(',', ''))
                    if close_val <= 0:
                        continue
                    klines.append({
                        'day': day,
                        'open': float(row.get('open', '0').replace('$', '').replace(',', '')) or close_val,
                        'high': float(row.get('high', '0').replace('$', '').replace(',', '')) or close_val,
                        'low': float(row.get('low', '0').replace('$', '').replace(',', '')) or close_val,
                        'close': close_val,
                        'volume': float(row.get('volume', '0').replace(',', '')),
                    })
                except (ValueError, TypeError, IndexError):
                    continue
            if len(klines) >= 10:
                return klines
    except Exception:
        pass

    return _us_kline_fallback(ticker)


def _us_kline_fallback(ticker: str) -> list[dict]:
    """Minimal fallback: 2-day data from Sina real-time, for basic change tracking only."""
    import subprocess
    try:
        result = subprocess.run(
            ['curl', '-s', '--max-time', '10',
             '-H', 'Referer: https://finance.sina.com.cn',
             f'https://hq.sinajs.cn/list=gb_{ticker.lower()}'],
            capture_output=True, timeout=15
        )
        if result.returncode != 0 or not result.stdout:
            return []
        raw = result.stdout.decode('utf-8', errors='replace').strip()
        if not raw or '=""' in raw or '"' not in raw:
            return []

        data_str = raw.split('"')[1]
        if not data_str:
            return []
        fields = data_str.split(',')
        if len(fields) < 12:
            return []

        # Sina US: 1=price, 2=chg_pct, 5=prev_close, 6=high, 7=low, 8=52w_high, 9=52w_low, 10=vol, 11=avg_vol
        price = float(fields[1]) if fields[1] else 0
        chg_pct = float(fields[2]) if len(fields) > 2 and fields[2] else 0
        prev_close = float(fields[5]) if len(fields) > 5 and fields[5] else (price / (1 + chg_pct / 100) if chg_pct != 0 else price)
        high_today = float(fields[6]) if len(fields) > 6 and fields[6] else price
        low_today = float(fields[7]) if len(fields) > 7 and fields[7] else price
        high_52w = float(fields[8]) if len(fields) > 8 and fields[8] else price
        low_52w = float(fields[9]) if len(fields) > 9 and fields[9] else price
        volume = float(fields[10]) if len(fields) > 10 and fields[10] else 0
        avg_volume = float(fields[11]) if len(fields) > 11 and fields[11] else volume

        from datetime import datetime, timedelta
        today = datetime.now().strftime('%Y-%m-%d')
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')

        # Return 2 real data points with 52-week context embedded
        # compute_signals will see <30 days and report "insufficient data" for now,
        # but the caller can still show price/change/52w position
        return [
            {'day': yesterday, 'open': prev_close, 'high': high_today, 'low': low_today,
             'close': prev_close, 'volume': avg_volume,
             '_52w_high': high_52w, '_52w_low': low_52w},
            {'day': today, 'open': prev_close, 'high': high_today, 'low': low_today,
             'close': price, 'volume': volume,
             '_52w_high': high_52w, '_52w_low': low_52w},
        ]
    except Exception as e:
        logger.debug(f"US kline fallback failed for {ticker}: {e}")
        return []


def compute_signals(klines: list[dict], name: str, ticker: str, market: str) -> dict:
    """Compute all quantifiable buy/sell signals from k-line data."""
    # Extract 52-week context from fallback data if present
    w52_high = klines[-1].get('_52w_high', 0) if klines else 0
    w52_low = klines[-1].get('_52w_low', 0) if klines else 0

    if len(klines) < 30:
        # Minimal info from limited data (fallback mode)
        if len(klines) >= 2:
            last_close = klines[-1]['close']
            prev_close = klines[-2]['close']
            change_pct = (last_close - prev_close) / prev_close * 100 if prev_close > 0 else 0
            details = {
                'lastClose': round(last_close, 2), 'prevClose': round(prev_close, 2),
                'changePct': round(change_pct, 2),
                'high60': round(w52_high, 2) if w52_high else None,
                'low60': round(w52_low, 2) if w52_low else None,
                'fromHigh60': round((last_close - w52_high) / w52_high * 100, 1) if w52_high else None,
                'fromLow60': round((last_close - w52_low) / w52_low * 100, 1) if w52_low else None,
                'volMa5': None, 'volMa20': None, 'lastVol': klines[-1].get('volume', 0),
                'fallback': True,
            }
            return {'ticker': ticker, 'name': name, 'market': market, 'signals': [], 'details': details,
                    'klines': len(klines), 'error': 'insufficient data (using real-time only)'}
        return {'ticker': ticker, 'name': name, 'market': market, 'signals': [], 'error': 'insufficient data'}

    closes = [k['close'] for k in klines]
    volumes = [k['volume'] for k in klines]
    highs = [k['high'] for k in klines]
    lows = [k['low'] for k in klines]

    n = len(klines)
    last = n - 1
    high60 = max(highs[-60:]) if len(highs) >= 60 else max(highs)
    low60 = min(lows[-60:]) if len(lows) >= 60 else min(lows)
    high20 = max(highs[-20:]) if len(highs) >= 20 else high60
    low20 = min(lows[-20:]) if len(lows) >= 20 else low60
    vol_ma5 = sum(volumes[-5:]) / 5
    vol_ma20 = sum(volumes[-20:]) / 20 if len(volumes) >= 20 else vol_ma5
    if vol_ma20 <= 0:
        vol_ma20 = 1  # safeguard against division by zero (shouldn't happen with 30+ days)
    last_close = closes[last]
    last_vol = volumes[last]
    prev_close = closes[last - 1] if last > 0 else last_close

    change_pct = (last_close - prev_close) / prev_close * 100 if prev_close > 0 else 0
    from_high60 = (last_close - high60) / high60 * 100 if high60 > 0 else 0
    from_low60 = (last_close - low60) / low60 * 100 if low60 > 0 else 0

    signals = []
    details = {
        'lastClose': round(last_close, 2), 'prevClose': round(prev_close, 2),
        'changePct': round(change_pct, 2),
        'high60': round(high60, 2), 'low60': round(low60, 2),
        'fromHigh60': round(from_high60, 1), 'fromLow60': round(from_low60, 1),
        'volMa5': round(vol_ma5, 0), 'volMa20': round(vol_ma20, 0),
        'lastVol': round(last_vol, 0),
    }

    # ── Signal S2 (卖点2): 高位放量滞涨 ──
    # Backtest: near_high=5→46.4% 5d win, near_high=10→50.5% 5d win (better coverage)
    near_high = abs(from_high60) <= 10
    vol_spike = last_vol > vol_ma20 * 2.0
    no_breakout = last_close <= high60 * 1.005
    if near_high and vol_spike and no_breakout:
        signals.append({
            'type': 'sell', 'code': 'S2', 'name': '高位放量滞涨',
            'desc': f'距60日高仅{from_high60:+.1f}%，成交量突增{last_vol/vol_ma20:.1f}倍但未突破前高¥{high60:.2f}，警惕主力出货',
            'severity': 'high'
        })

    # ── Signal S1 (卖点1): 连续放量加速上涨 ──
    # Backtest: cons_up=3→48.1% 5d win, cons_up=4→61.1% (better quality, fewer signals)
    if change_pct > 0:
        cons_up = 0
        for i in range(last, max(last - 5, 0), -1):
            if closes[i] > closes[i - 1]:
                cons_up += 1
            else:
                break
        vol_expanding = all(volumes[i] > volumes[i - 1] for i in range(last, max(last - cons_up + 1, 1), -1))
        accelerating = cons_up >= 4 and (closes[last] - closes[last - cons_up]) / closes[last - cons_up] > 0.05
        if cons_up >= 4 and vol_expanding and accelerating:
            signals.append({
                'type': 'sell', 'code': 'S1', 'name': '连续放量加速上涨',
                'desc': f'连涨{cons_up}天+量能递增+加速，乖离率偏大，建议分批减仓锁定利润',
                'severity': 'medium'
            })

    # ── Signal S3 (卖点3): 连续阴跌 + 无止跌形态 ──
    cons_down = 0
    for i in range(last, max(last - 10, 0), -1):
        if closes[i] < closes[i - 1]:
            cons_down += 1
        else:
            break
    open_price = klines[last]['open']
    body = abs(last_close - open_price)
    if closes[last] > 0:
        lower_shadow = min(last_close, open_price) - lows[last]
        body_ratio = body / closes[last] if closes[last] > 0 else 0
        has_bottom_pattern = body_ratio < 0.005 and lower_shadow > body * 2
    else:
        has_bottom_pattern = False

    if cons_down >= 4 and not has_bottom_pattern:
        signals.append({
            'type': 'sell', 'code': 'S3', 'name': '连续阴跌无止跌信号',
            'desc': f'已连跌{cons_down}天，今日跌幅{change_pct:+.2f}%，未出现止跌形态（十字星/锤子线），风险持续',
            'severity': 'high'
        })

    # ── Signal B1 (买点1): 低位缩量筑底 ──
    # Backtest: near_low=8→52.4% 5d win (best), near_low=10→47.9%
    near_low = abs(from_low60) <= 8
    vol_shrinking = vol_ma5 < vol_ma20 * 0.7
    range5 = (max(highs[-5:]) - min(lows[-5:])) / closes[last] * 100 if closes[last] > 0 else 100
    consolidating = range5 < 8
    if near_low and vol_shrinking and consolidating:
        signals.append({
            'type': 'buy', 'code': 'B1', 'name': '低位缩量筑底',
            'desc': f'距60日低仅{from_low60:+.1f}%，5日均量萎缩至20日均量{vol_ma5/vol_ma20*100:.0f}%，5日振幅仅{range5:.1f}%，底部吸筹迹象',
            'severity': 'high'
        })

    # ── Signal B3 (买点3): 缩量涨停 ──
    limit_up_threshold = 9.5 if market == 'cn' else 15
    if change_pct >= limit_up_threshold and last_vol < volumes[last - 1] * 0.9:
        signals.append({
            'type': 'buy', 'code': 'B3', 'name': '缩量涨停',
            'desc': f'涨幅{change_pct:+.1f}%，成交量较昨日缩小{(1-last_vol/volumes[last-1])*100:.0f}%，筹码锁定良好，看涨',
            'severity': 'high'
        })

    # ── Signal B4 (买点4): 放量突破压力位 ──
    # Backtest: original condition (just broke above high60) never triggered in 10 stocks x 2 years.
    # Relaxed: near high with strong volume, or recent breakout with volume confirmation.
    near_high20 = last_close >= high20 * 0.97  # within 3% of 20d high
    vol_breakout = last_vol > vol_ma20 * 1.5
    price_surge = change_pct >= 2  # notable daily gain
    if near_high20 and vol_breakout and price_surge:
        signals.append({
            'type': 'buy', 'code': 'B4', 'name': '放量突破压力位',
            'desc': f'涨{change_pct:+.1f}%逼近20日高点，成交量是20日均量{last_vol/vol_ma20:.1f}倍，有望突破',
            'severity': 'high'
        })

    return {
        'ticker': ticker, 'name': name, 'market': market,
        'signals': signals, 'details': details, 'klines': len(klines)
    }


def run_signal_analysis(tickers: list, data_dir: str) -> dict:
    """Full quantitative signal analysis: fetch k-line, compute technical signals."""

    all_results = []
    for t in tickers:
        ticker = t.get('ticker', '')
        name = t.get('name', ticker)
        market = t.get('market', 'cn')
        if not ticker or ticker == 'NULL':
            continue

        klines = fetch_kline(market, ticker, days=60)
        if not klines:
            all_results.append({'ticker': ticker, 'name': name, 'market': market, 'signals': [], 'error': 'kline data unavailable'})
            continue

        result = compute_signals(klines, name, ticker, market)
        all_results.append(result)

    return {
        "signals": all_results,
        "timestamp": time.time(),
        "totalStocks": len(tickers),
        "stocksWithSignals": sum(1 for r in all_results if r.get('signals')),
    }
