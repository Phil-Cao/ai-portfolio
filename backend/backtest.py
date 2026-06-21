"""
Backtest signal parameters against 2 years of historical A-share daily data.
Tests each signal's predictive power and suggests parameter optimizations.
"""
import json, time, subprocess, sys, io
from datetime import datetime, timedelta
from collections import defaultdict

# ============================================================
# DATA FETCHING
# ============================================================
def fetch_kline_history(ticker: str, days: int = 500) -> list[dict]:
    """Fetch extended daily k-line for A-share stocks via Sina."""
    prefix = 'sh' if ticker.startswith(('6', '5', '9', '688')) else 'sz'
    url = f'https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketData.getKLineData?symbol={prefix}{ticker}&scale=240&ma=no&datalen={days}'
    try:
        result = subprocess.run(
            ['curl', '-s', '--max-time', '20', '-H', 'Referer: https://finance.sina.com.cn', url],
            capture_output=True, timeout=25
        )
        if result.returncode != 0 or not result.stdout:
            return []
        raw = result.stdout.decode('utf-8', errors='replace').strip()
        if not raw or raw.startswith('null'):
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
        return []


def fetch_us_kline_history(ticker: str) -> list[dict]:
    """Fetch 2-year daily k-line for US stocks via NASDAQ API (free, no key)."""
    import urllib.request, ssl
    from datetime import datetime as dt, timedelta as td

    today = dt.now().strftime('%Y-%m-%d')
    two_years_ago = (dt.now() - td(days=730)).strftime('%Y-%m-%d')
    url = f'https://api.nasdaq.com/api/quote/{ticker.upper()}/historical?assetclass=stocks&fromdate={two_years_ago}&limit=500&todate={today}'
    ctx = ssl.create_default_context()
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Accept-Language': 'en-US,en;q=0.9',
        'Origin': 'https://www.nasdaq.com',
        'Referer': 'https://www.nasdaq.com/',
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        resp = urllib.request.urlopen(req, context=ctx, timeout=20)
        data = json.loads(resp.read().decode('utf-8'))
        rows = data.get('data', {}).get('tradesTable', {}).get('rows', [])
        if not rows:
            return []

        klines = []
        for row in reversed(rows):  # NASDAQ returns newest first, we want oldest first
            try:
                # Parse US date: '06/12/2026' -> '2026-06-12'
                date_str = row.get('date', '')
                parts = date_str.split('/')
                if len(parts) == 3:
                    day = f'{parts[2]}-{parts[0].zfill(2)}-{parts[1].zfill(2)}'
                else:
                    continue

                # Parse dollar amounts: '$205.19' -> 205.19
                close_val = float(row.get('close', '0').replace('$', '').replace(',', ''))
                open_val = float(row.get('open', '0').replace('$', '').replace(',', ''))
                high_val = float(row.get('high', '0').replace('$', '').replace(',', ''))
                low_val = float(row.get('low', '0').replace('$', '').replace(',', ''))
                vol_val = float(row.get('volume', '0').replace(',', ''))

                if close_val <= 0:
                    continue

                klines.append({
                    'day': day,
                    'open': open_val or close_val,
                    'high': high_val or close_val,
                    'low': low_val or close_val,
                    'close': close_val,
                    'volume': vol_val,
                })
            except (ValueError, TypeError, IndexError):
                continue

        return klines
    except Exception as e:
        print(f'    NASDAQ fetch failed for {ticker}: {e}')
        return []


# ============================================================
# SIGNAL DETECTION (mirrors signal_analysis.py exactly)
# ============================================================
def detect_signals(klines: list[dict], idx: int, market: str = 'cn') -> list[dict]:
    """Run signal detection at a specific point in time (idx = 'today')."""
    if idx < 60:  # need 60 days of history
        return []

    # Slice data up to and including idx (no look-ahead)
    window = klines[:idx + 1]
    closes = [k['close'] for k in window]
    volumes = [k['volume'] for k in window]
    highs = [k['high'] for k in window]
    lows = [k['low'] for k in window]

    n = len(window)
    last = n - 1
    high60 = max(highs[-60:])
    low60 = min(lows[-60:])
    high20 = max(highs[-20:]) if n >= 20 else high60
    low20 = min(lows[-20:]) if n >= 20 else low60
    vol_ma5 = sum(volumes[-5:]) / 5
    vol_ma20 = sum(volumes[-20:]) / 20 if n >= 20 else vol_ma5
    if vol_ma20 <= 0:
        vol_ma20 = 1
    last_close = closes[last]
    last_vol = volumes[last]
    prev_close = closes[last - 1]

    change_pct = (last_close - prev_close) / prev_close * 100 if prev_close > 0 else 0
    from_high60 = (last_close - high60) / high60 * 100 if high60 > 0 else 0
    from_low60 = (last_close - low60) / low60 * 100 if low60 > 0 else 0

    signals = []

    # S2: 高位放量滞涨
    if abs(from_high60) <= 5 and last_vol > vol_ma20 * 2.0 and last_close <= high60 * 1.005:
        signals.append({'type': 'sell', 'code': 'S2'})

    # S1: 连续放量加速上涨
    if change_pct > 0:
        cons_up = 0
        for i in range(last, max(last - 5, 0), -1):
            if closes[i] > closes[i - 1]:
                cons_up += 1
            else:
                break
        vol_expanding = all(volumes[i] > volumes[i - 1] for i in range(last, max(last - cons_up + 1, 1), -1))
        if cons_up >= 3 and vol_expanding and (closes[last] - closes[last - cons_up]) / closes[last - cons_up] > 0.05:
            signals.append({'type': 'sell', 'code': 'S1'})

    # S3: 连续阴跌无止跌
    cons_down = 0
    for i in range(last, max(last - 10, 0), -1):
        if closes[i] < closes[i - 1]:
            cons_down += 1
        else:
            break
    open_price = klines[idx]['open']
    body = abs(last_close - open_price)
    if closes[last] > 0:
        lower_shadow = min(last_close, open_price) - lows[last]
        body_ratio = body / closes[last]
        has_bottom = body_ratio < 0.005 and lower_shadow > body * 2
    else:
        has_bottom = False
    if cons_down >= 4 and not has_bottom:
        signals.append({'type': 'sell', 'code': 'S3'})

    # B1: 低位缩量筑底
    near_low = abs(from_low60) <= 10
    vol_shrink = vol_ma5 < vol_ma20 * 0.7
    range5 = (max(highs[-5:]) - min(lows[-5:])) / closes[last] * 100 if closes[last] > 0 else 100
    if near_low and vol_shrink and range5 < 8:
        signals.append({'type': 'buy', 'code': 'B1'})

    # B3: 缩量涨停 (A-share 9.5%, US 15%)
    limit_up = 9.5 if market == 'cn' else 15
    if change_pct >= limit_up and last_vol < volumes[last - 1] * 0.9:
        signals.append({'type': 'buy', 'code': 'B3'})

    # B4: 放量突破压力位
    broke_h60 = last_close > high60 and prev_close <= high60
    broke_h20 = last_close > high20 and prev_close <= high20
    if (broke_h60 or broke_h20) and last_vol > vol_ma20 * 1.5:
        signals.append({'type': 'buy', 'code': 'B4'})

    return signals


# ============================================================
# BACKTEST ENGINE
# ============================================================
def backtest_stock(ticker: str, name: str, market: str = 'cn'):
    """Run backtest on a single stock, return per-signal statistics."""
    klines = fetch_kline_history(ticker, days=500) if market == 'cn' else fetch_us_kline_history(ticker)
    if len(klines) < 120:
        print(f'  {name}({ticker}): insufficient data ({len(klines)} days)')
        return None

    # For each day with signals, compute forward returns
    horizons = [1, 3, 5, 10, 20]
    results = defaultdict(list)  # code -> [{horizon: return}, ...]

    for idx in range(60, len(klines) - 20):  # leave 20 days for forward testing
        sigs = detect_signals(klines, idx, market)
        if not sigs:
            continue

        entry_price = klines[idx]['close']
        for sig in sigs:
            row = {'day': klines[idx]['day'], 'entry': entry_price}
            for h in horizons:
                if idx + h < len(klines):
                    fwd_price = klines[idx + h]['close']
                    # For sell signals: win = price went DOWN; for buy signals: win = price went UP
                    ret = (fwd_price - entry_price) / entry_price * 100
                    if sig['type'] == 'sell':
                        ret = -ret  # invert: sell signal wins if price drops
                    row[f'h{h}'] = round(ret, 2)
            results[sig['code']].append(row)

    return dict(results)


def summarize(signal_code: str, signal_type: str, rows: list[dict]):
    """Compute statistics for a signal's backtest results."""
    if not rows:
        return None

    horizons = [1, 3, 5, 10, 20]
    stats = {'code': signal_code, 'type': signal_type, 'count': len(rows)}

    for h in horizons:
        key = f'h{h}'
        returns = [r[key] for r in rows if key in r]
        if not returns:
            continue
        wins = sum(1 for r in returns if r > 0)
        win_rate = wins / len(returns) * 100
        avg_ret = sum(returns) / len(returns)
        # Simple hit ratio: percentage of times signal was directionally correct
        stats[f'win{h}d'] = round(win_rate, 1)
        stats[f'avg{h}d'] = round(avg_ret, 2)

    return stats


# ============================================================
# PARAMETER SWEEP
# ============================================================
def sweep_parameter(klines_list: list, param_name: str, values: list, signal_code: str, market: str = 'cn'):
    """Test different parameter values to find optimal threshold."""
    # klines_list = [(klines, name, ticker), ...]
    results = []
    for val in values:
        total_wins = 0
        total_trades = 0
        total_ret = 0

        for klines, name, ticker, mkt in klines_list:
            for idx in range(60, len(klines) - 10):
                sigs = detect_signals_with_param(klines, idx, param_name, val, mkt)
                for sig in sigs:
                    if sig['code'] != signal_code:
                        continue
                    entry = klines[idx]['close']
                    if idx + 5 < len(klines):
                        fwd = klines[idx + 5]['close']
                        ret = (fwd - entry) / entry * 100
                        if sig['type'] == 'sell':
                            ret = -ret
                        if ret > 0:
                            total_wins += 1
                        total_trades += 1
                        total_ret += ret

        if total_trades > 0:
            results.append({
                'param': param_name, 'value': val,
                'trades': total_trades,
                'win_rate': round(total_wins / total_trades * 100, 1),
                'avg_ret': round(total_ret / total_trades, 2),
            })

    return results


def detect_signals_with_param(klines, idx, param_name, param_val, market='cn'):
    """Modified signal detection with a custom parameter value."""
    # This is a simplified version that only overrides the specific parameter
    if idx < 60:
        return []

    window = klines[:idx + 1]
    closes = [k['close'] for k in window]
    volumes = [k['volume'] for k in window]
    highs = [k['high'] for k in window]
    lows = [k['low'] for k in window]

    n = len(window)
    last = n - 1
    high60 = max(highs[-60:])
    low60 = min(lows[-60:])
    high20 = max(highs[-20:]) if n >= 20 else high60
    vol_ma5 = sum(volumes[-5:]) / 5
    vol_ma20 = sum(volumes[-20:]) / 20 if n >= 20 else vol_ma5
    if vol_ma20 <= 0:
        vol_ma20 = 1
    last_close = closes[last]
    last_vol = volumes[last]
    prev_close = closes[last - 1]

    change_pct = (last_close - prev_close) / prev_close * 100 if prev_close > 0 else 0
    from_high60 = (last_close - high60) / high60 * 100 if high60 > 0 else 0
    from_low60 = (last_close - low60) / low60 * 100 if low60 > 0 else 0

    signals = []

    # Apply custom parameter overrides
    p = {
        's2_near_high': 5, 's2_vol_spike': 2.0, 's2_no_breakout': 1.005,
        's1_cons_up': 3, 's1_accel': 0.05,
        's3_cons_down': 4,
        'b1_near_low': 10, 'b1_vol_shrink': 0.7, 'b1_range': 8,
        'b3_limit_up': 9.5, 'b3_vol_ratio': 0.9,
        'b4_vol_breakout': 1.5,
    }
    p[param_name] = param_val

    # S2
    if abs(from_high60) <= p['s2_near_high'] and last_vol > vol_ma20 * p['s2_vol_spike'] and last_close <= high60 * p['s2_no_breakout']:
        signals.append({'type': 'sell', 'code': 'S2'})

    # S1
    if change_pct > 0:
        cons_up = 0
        for i in range(last, max(last - 5, 0), -1):
            if closes[i] > closes[i - 1]: cons_up += 1
            else: break
        vol_expanding = all(volumes[i] > volumes[i - 1] for i in range(last, max(last - cons_up + 1, 1), -1))
        if cons_up >= p['s1_cons_up'] and vol_expanding and (closes[last] - closes[last - cons_up]) / closes[last - cons_up] > p['s1_accel']:
            signals.append({'type': 'sell', 'code': 'S1'})

    # S3
    cons_down = 0
    for i in range(last, max(last - 10, 0), -1):
        if closes[i] < closes[i - 1]: cons_down += 1
        else: break
    open_price = klines[idx]['open']
    body = abs(last_close - open_price)
    has_bottom = False
    if closes[last] > 0:
        lower_shadow = min(last_close, open_price) - lows[last]
        body_ratio = body / closes[last]
        has_bottom = body_ratio < 0.005 and lower_shadow > body * 2
    if cons_down >= p['s3_cons_down'] and not has_bottom:
        signals.append({'type': 'sell', 'code': 'S3'})

    # B1
    if abs(from_low60) <= p['b1_near_low'] and vol_ma5 < vol_ma20 * p['b1_vol_shrink']:
        range5 = (max(highs[-5:]) - min(lows[-5:])) / closes[last] * 100 if closes[last] > 0 else 100
        if range5 < p['b1_range']:
            signals.append({'type': 'buy', 'code': 'B1'})

    # B3
    limit_up = p['b3_limit_up'] if market == 'cn' else 15
    if change_pct >= limit_up and last_vol < volumes[last - 1] * p['b3_vol_ratio']:
        signals.append({'type': 'buy', 'code': 'B3'})

    # B4
    broke_h60 = last_close > high60 and prev_close <= high60
    broke_h20 = last_close > high20 and prev_close <= high20
    if (broke_h60 or broke_h20) and last_vol > vol_ma20 * p['b4_vol_breakout']:
        signals.append({'type': 'buy', 'code': 'B4'})

    return signals


# ============================================================
# MAIN
# ============================================================
if __name__ == '__main__':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    # Representative stocks from different sectors
    CN_STOCKS = [
        ('688256', '寒武纪', '算力'),
        ('300308', '中际旭创', '互联'),
        ('601869', '长飞光纤', '光纤'),
        ('300502', '新易盛', '互联'),
        ('600900', '长江电力', '电力'),
        ('600406', '国电南瑞', '电力'),
        ('002463', '沪电股份', 'PCB'),
        ('688008', '澜起科技', '存储'),
        ('002837', '英维克', '散热'),
        ('601138', '工业富联', '服务器'),
    ]

    US_STOCKS = [
        ('NVDA', 'NVIDIA', '算力'),
        ('AVGO', 'Broadcom', '算力'),
        ('TSLA', 'Tesla', '物理AI'),
        ('MSFT', 'Microsoft', '云'),
        ('AMZN', 'Amazon', '云'),
        ('MU', 'Micron', '存储'),
        ('VRT', 'Vertiv', '散热'),
        ('ANET', 'Arista', '互联'),
        ('CEG', 'Constellation', '电力'),
        ('GEV', 'GE Vernova', '电力'),
    ]

    print('=' * 70)
    print('买卖点信号回测报告')
    print(f'回测标的: {len(CN_STOCKS)} 只 A 股 + {len(US_STOCKS)} 只美股 = {len(CN_STOCKS)+len(US_STOCKS)} 只')
    print(f'数据: A股 Sina / 美股 NASDAQ | 近 2 年日线')
    print(f'回测日期: {datetime.now().strftime("%Y-%m-%d %H:%M")}')
    print('=' * 70)
    print()

    # ============================
    # PHASE 1: Collect data
    # ============================
    print('>>> 阶段 1: 拉取历史数据...')
    all_klines = []

    print('  [A股]')
    for ticker, name, sector in CN_STOCKS:
        klines = fetch_kline_history(ticker, days=500)
        if len(klines) >= 120:
            all_klines.append((klines, name, ticker, 'cn'))
            start_day = klines[0].get('day', '?')
            end_day = klines[-1].get('day', '?')
            print(f'    {name}({ticker}): {len(klines)} 天 [{start_day} ~ {end_day}]')
        else:
            print(f'    {name}({ticker}): 数据不足, 跳过')
        time.sleep(0.3)

    print('  [美股]')
    for ticker, name, sector in US_STOCKS:
        klines = fetch_us_kline_history(ticker)
        if len(klines) >= 120:
            all_klines.append((klines, name, ticker, 'us'))
            start_day = klines[0].get('day', '?')
            end_day = klines[-1].get('day', '?')
            print(f'    {name}({ticker}): {len(klines)} 天 [{start_day} ~ {end_day}]')
        else:
            print(f'    {name}({ticker}): 数据不足 ({len(klines)} 天), 跳过')
        time.sleep(1.0)  # Be polite to NASDAQ API

    print(f'  有效标的: {len(all_klines)}/{len(CN_STOCKS)+len(US_STOCKS)}')
    print()
    print()

    # ============================
    # PHASE 2: Run backtest
    # ============================
    print('>>> 阶段 2: 逐日扫描信号 + 计算前向收益...')
    all_signal_results = defaultdict(list)
    total_days_scanned = 0
    total_signals_fired = 0

    for klines, name, ticker, market in all_klines:
        stock_results = backtest_stock(ticker, name, market)
        if stock_results is None:
            continue
        for code, rows in stock_results.items():
            all_signal_results[code].extend(rows)
            total_signals_fired += len(rows)
        total_days_scanned += len(klines) - 80  # approx

    print(f'  扫描天数: ~{total_days_scanned} | 触发信号: {total_signals_fired}')
    print()

    # ============================
    # PHASE 3: Per-signal statistics
    # ============================
    print('>>> 阶段 3: 单信号统计 (前向收益 = 方向正确则为正)...')
    print()
    signal_names = {
        'S1': ('卖点1', 'sell', '连续放量加速上涨'),
        'S2': ('卖点2', 'sell', '高位放量滞涨'),
        'S3': ('卖点3', 'sell', '连续阴跌无止跌'),
        'B1': ('买点1', 'buy', '低位缩量筑底'),
        'B3': ('买点3', 'buy', '缩量涨停'),
        'B4': ('买点4', 'buy', '放量突破压力位'),
    }

    print(f'  {"信号":<6} {"名称":<16} {"次数":<6} {"1日胜率":<8} {"3日胜率":<8} {"5日胜率":<8} {"10日胜率":<9} {"20日胜率":<9} {"5日均收":<8}')
    print(f'  {"-"*6} {"-"*16} {"-"*6} {"-"*8} {"-"*8} {"-"*8} {"-"*9} {"-"*9} {"-"*8}')

    all_stats = []
    for code in ['S1', 'S2', 'S3', 'B1', 'B3', 'B4']:
        rows = all_signal_results.get(code, [])
        stats = summarize(code, signal_names[code][1], rows)
        if stats:
            all_stats.append(stats)
            name_cn = signal_names[code][2]
            print(f'  {code:<6} {name_cn:<16} {stats["count"]:<6} '
                  f'{stats.get("win1d","-"):<8} {stats.get("win3d","-"):<8} '
                  f'{stats.get("win5d","-"):<8} {stats.get("win10d","-"):<9} '
                  f'{stats.get("win20d","-"):<9} {stats.get("avg5d","-"):<8}')
        else:
            print(f'  {code:<6} {signal_names[code][2]:<16} {"0":<6} (信号未触发)')

    print()
    print('  胜率解读: 买入信号 >50% = 看涨有效 | 卖出信号 >50% = 看跌有效')
    print('  均收解读: avg5d = 信号触发后5个交易日的方向加权平均收益%')
    print()

    # ============================
    # PHASE 4: Parameter sweep
    # ============================
    print('>>> 阶段 4: 参数扫描优化...')
    print()

    # Define sweeps for key parameters
    sweeps = [
        # (param_name, values_to_test, signal_code, description)
        ('s2_near_high', [3, 5, 7, 10], 'S2', '高位判断阈值(%)'),
        ('b1_near_low', [5, 8, 10, 12, 15], 'B1', '低位判断阈值(%)'),
        ('b1_vol_shrink', [0.5, 0.6, 0.7, 0.8], 'B1', '量缩比例'),
        ('s1_cons_up', [2, 3, 4, 5], 'S1', '连涨天数'),
        ('b4_vol_breakout', [1.2, 1.5, 2.0, 2.5], 'B4', '突破量比'),
    ]

    for param_name, values, sig_code, desc in sweeps:
        results = sweep_parameter(all_klines, param_name, values, sig_code)
        if not results:
            continue
        # Find best by win_rate * trades (balance between accuracy and frequency)
        best = max(results, key=lambda r: r['win_rate'] * min(r['trades'], 100))

        print(f'  [{sig_code}] {desc} ({param_name}):')
        for r in results:
            marker = ' <<<' if r['value'] == best['value'] else ''
            print(f'    值={r["value"]:<6} 信号数={r["trades"]:<6} 胜率={r["win_rate"]}%  均收(5d)={r["avg_ret"]}%{marker}')
        print(f'    => 最优值: {best["value"]} (胜率{best["win_rate"]}%, 交易{best["trades"]}次)')
        print()

    # ============================
    # PHASE 5: Recommendations
    # ============================
    print('=' * 70)
    print('>>> 阶段 5: 优化建议')
    print('=' * 70)
    print()

    current_params = {
        's1_cons_up': 3, 's1_accel': 0.05,
        's2_near_high': 5, 's2_vol_spike': 2.0,
        's3_cons_down': 4,
        'b1_near_low': 10, 'b1_vol_shrink': 0.7, 'b1_range': 8,
        'b3_limit_up': 9.5, 'b3_vol_ratio': 0.9,
        'b4_vol_breakout': 1.5,
    }

    # Re-sweep to find best params with sufficient trade count
    recommendations = []
    for param_name, values, sig_code, desc in sweeps:
        results = sweep_parameter(all_klines, param_name, values, sig_code)
        if not results:
            continue
        # Filter for minimum 10 trades for statistical significance
        valid = [r for r in results if r['trades'] >= 10]
        if not valid:
            continue
        best = max(valid, key=lambda r: r['win_rate'])
        current = current_params.get(param_name)
        if best['value'] != current and best['win_rate'] > 55:
            recommendations.append({
                'param': param_name, 'desc': desc, 'signal': sig_code,
                'current': current, 'proposed': best['value'],
                'current_win': next((r['win_rate'] for r in results if r['value'] == current), 0),
                'proposed_win': best['win_rate'],
            })

    if recommendations:
        print('  建议调整的参数:')
        print()
        for r in recommendations:
            print(f'  {r["signal"]} | {r["desc"]} ({r["param"]}):')
            print(f'    当前值: {r["current"]} (胜率 {r["current_win"]}%)')
            print(f'    建议值: {r["proposed"]} (胜率 {r["proposed_win"]}%)')
            print()
    else:
        print('  当前参数整体合理，无需大幅调整。')
        print('  部分信号因触发次数过少（<10次）无法做统计显著性判断，')
        print('  建议继续积累数据后再次回测。')

    print('=' * 70)
    print('回测完成')
    print('=' * 70)
