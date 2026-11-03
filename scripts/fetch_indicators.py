"""拆彈指標：可自動取得的公開數據 → data/indicators/latest.json

對應復華 00418A〈拆彈行動〉簡報第 24 頁「拆彈總表」的追蹤指標，只收公開來源：
  FRED（美債殖利率、實質利率、通膨預期、高收益債利差、Baa、新台幣、M2、銀行信貸）
  證交所（加權指數、三大法人）、Yahoo Finance（Neocloud 股價）
  SEC EDGAR XBRL（四大 CSP＋Oracle 的 capex、營運現金流、利息保障倍數）
  Polymarket（期中選舉兩院機率，盡力而為）
設計原則同 daily_collect.py：每個來源獨立 try/except，失敗列在 failures，不讓整份失敗；同一天重跑覆蓋。
注意：簡報的「AI 高收益債利差」是券商自編，這裡用 FRED 全體高收益 OAS 當代理，口徑不同，頁面要註明。
用法：python scripts/fetch_indicators.py
"""
import datetime as dt
import json
import os
import pathlib
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'indicators'
TZ = dt.timezone(dt.timedelta(hours=8))
UA = {'User-Agent': 'Mozilla/5.0 (market-brief personal research; github.com/wky312/market-brief)'}
SEC_CONTACT = os.environ.get('SEC_CONTACT', '').strip()
SEC_UA = {'User-Agent': 'market-brief personal research %s' % SEC_CONTACT, 'Accept-Encoding': 'gzip, deflate'}

FRED = {  # id: (名稱, 單位)
    'DGS10': ('美國 10 年期公債殖利率', '%'),
    'DFII10': ('10 年期實質利率（TIPS）', '%'),
    'T10YIE': ('10 年期通膨預期', '%'),
    'BAMLH0A0HYM2': ('美國高收益債利差（全體 OAS，AI 專屬指數的代理）', '%'),
    'DBAA': ('Baa 公司債殖利率', '%'),
    'DEXTAUS': ('新台幣／美元', 'TWD'),
    'M2SL': ('M2 貨幣供給（十億美元）', 'B USD'),
    'TOTBKCR': ('銀行信貸總額（十億美元）', 'B USD'),
}
NEOCLOUD = {'CRWV': 'CoreWeave', 'NBIS': 'Nebius', 'IREN': 'IREN'}
CSP = {'MSFT': ('微軟', 789019), 'GOOGL': ('Alphabet', 1652044), 'AMZN': ('亞馬遜', 1018724),
       'META': ('Meta', 1326801), 'ORCL': ('甲骨文', 1341439)}
CAPEX_TAGS = ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets']
OCF_TAGS = ['NetCashProvidedByUsedInOperatingActivities']
OPINC_TAGS = ['OperatingIncomeLoss']
INT_TAGS = ['InterestExpense', 'InterestExpenseNonoperating', 'InterestExpenseDebt']  # 各家口徑不同，利息保障倍數僅供試算

failures = []


def get(url, retries=3, **kw):
    last = None
    for i in range(retries):
        try:
            r = requests.get(url, timeout=40, **kw)
            r.raise_for_status()
            return r
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError) as e:
            last = e
            time.sleep(2 * (i + 1))
    raise last


def safe(name):
    def deco(fn):
        def wrap(*a, **k):
            try:
                return fn(*a, **k)
            except Exception as e:  # noqa: BLE001 — 單一來源失敗不影響其他
                failures.append(f'{name}：{type(e).__name__} {str(e)[:120]}')
                return None
        return wrap
    return deco


def load(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


# ---------------------------------------------------------------- FRED
@safe('FRED')
def fred(today):
    out = {}
    start = (today - dt.timedelta(days=400)).isoformat()
    for sid, (label, unit) in FRED.items():
        try:
            text = get('https://fred.stlouisfed.org/graph/fredgraph.csv', params={'id': sid, 'cosd': start}, headers=UA).text
        except Exception as e:  # noqa: BLE001
            failures.append(f'FRED {sid}：{type(e).__name__} {str(e)[:80]}')
            continue
        rows = []
        for line in text.strip().splitlines()[1:]:
            d, _, v = line.partition(',')
            try:
                rows.append((d, float(v)))
            except ValueError:
                continue  # FRED 用 '.' 表示該日無資料
        if rows:
            out[sid] = {'label': label, 'unit': unit, 'date': rows[-1][0], 'value': rows[-1][1], 'history': rows[-130:],
                        'url': f'https://fred.stlouisfed.org/series/{sid}'}
    return out


# ---------------------------------------------------------------- 台股：加權指數與三大法人
@safe('加權指數')
def taiex(today):
    rows = []
    for back in (2, 1, 0):
        m = (today.replace(day=1) - dt.timedelta(days=30 * back)).replace(day=1)
        j = get('https://www.twse.com.tw/rwd/zh/afterTrading/FMTQIK',
                params={'date': m.strftime('%Y%m%d'), 'response': 'json'}, headers=UA).json()
        for r in j.get('data') or []:
            y, mo, d = r[0].split('/')
            rows.append((f'{int(y) + 1911}-{mo}-{d}', float(r[4].replace(',', ''))))
        time.sleep(1)
    rows = sorted(set(rows))
    hi = max(rows, key=lambda x: x[1])
    last = rows[-1]
    return {'label': '加權指數', 'date': last[0], 'value': last[1], 'high': {'date': hi[0], 'value': hi[1]},
            'drawdown_pct': (last[1] / hi[1] - 1) * 100, 'history': rows[-130:],
            'url': 'https://www.twse.com.tw/zh/trading/historical/fmtqik.html'}


@safe('三大法人')
def flows(today):
    """逐日累積到 data/indicators/flows.json（單位：億元），月初到今天缺的日期補抓。"""
    path = OUT / 'flows.json'
    store = load(path, {})
    d = min(today.replace(day=1), today - dt.timedelta(days=21))  # 跨月的週也要補齊
    while d <= today:
        key = d.isoformat()
        if d.weekday() < 5 and key not in store:
            j = get('https://www.twse.com.tw/rwd/zh/fund/BFI82U',
                    params={'dayDate': d.strftime('%Y%m%d'), 'type': 'day', 'response': 'json'}, headers=UA).json()
            if j.get('stat') == 'OK' and j.get('data'):
                v = {name: float(diff.replace(',', '')) / 1e8 for name, _b, _s, diff in j['data']}
                store[key] = {'foreign': v.get('外資及陸資(不含外資自營商)', 0) + v.get('外資自營商', 0),
                              'trust': v.get('投信', 0), 'total': v.get('合計', 0)}
            elif d < today:
                store[key] = None  # 休市日，之後不再重抓
            time.sleep(1)
        d += dt.timedelta(days=1)
    path.write_text(json.dumps(store, ensure_ascii=False, indent=0, sort_keys=True), encoding='utf-8')
    days = sorted(k for k, v in store.items() if v)
    if not days:
        return None
    month = [k for k in days if k[:7] == today.isoformat()[:7]]
    streak = 0
    for k in reversed(days):
        if store[k]['trust'] > 0:
            streak += 1
        else:
            break
    last = days[-1]
    return {'date': last, 'foreign_day': store[last]['foreign'], 'trust_day': store[last]['trust'],
            'foreign_month': sum(store[k]['foreign'] for k in month), 'trust_month': sum(store[k]['trust'] for k in month),
            'month_days': len(month), 'trust_streak': streak,
            'foreign_last3': sum(store[k]['foreign'] for k in days[-3:]),
            'url': 'https://www.twse.com.tw/zh/trading/foreign/bfi82u.html'}


# ---------------------------------------------------------------- Neocloud 股價
@safe('Neocloud 股價')
def neocloud(today):
    import yfinance as yf
    out = {}
    start = today.replace(day=1) - dt.timedelta(days=7)
    df = yf.download(list(NEOCLOUD), start=start.isoformat(), progress=False, auto_adjust=False)
    if 'Close' not in df:  # 見 memory：yfinance 偶爾缺 Close 欄
        raise KeyError('Close')
    close = df['Close'].dropna(how='all')
    for sym, name in NEOCLOUD.items():
        s = close[sym].dropna()
        if s.empty:
            continue
        m = s[s.index >= today.replace(day=1).isoformat()]
        base = float(m.iloc[0]) if len(m) else float(s.iloc[0])
        out[sym] = {'name': name, 'date': s.index[-1].date().isoformat(), 'close': float(s.iloc[-1]),
                    'mtd_pct': (float(s.iloc[-1]) / base - 1) * 100,
                    'url': f'https://finance.yahoo.com/quote/{sym}'}
    return out


# ---------------------------------------------------------------- SEC：CSP 現金流與資本支出
def quarterly(units):
    """XBRL 的 10-Q／10-K 多為年度累計：同一會計年度起日下，用累計相減還原單季。回傳 {結束日: 單季值}。"""
    best = {}
    for e in units:
        if e.get('form') in ('10-Q', '10-K') and e.get('start'):
            k = (e['start'], e['end'])
            if k not in best or e['filed'] > best[k]['filed']:
                best[k] = e
    res = {}
    for (start, end), e in best.items():
        s, en = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
        days = (en - s).days
        if days <= 100:
            res[end] = e['val']
        elif days > 150:
            for (s2, e2), prev in best.items():
                if s2 == start and abs((dt.date.fromisoformat(e2) - (en - dt.timedelta(days=91))).days) <= 10:
                    res[end] = e['val'] - prev['val']
    return res


def pick(facts, tags):
    """各公司用的 XBRL 標籤不同，且舊標籤會停更（如 AMZN 的 PP&E 停在 2017），所以挑「最新季最晚」的那個。"""
    best = {}
    for t in tags:
        if t in facts and 'USD' in facts[t]['units']:
            q = quarterly(facts[t]['units']['USD'])
            if q and (not best or max(q) > max(best)):
                best = q
    return best


@safe('SEC CSP')
def csp():
    if not SEC_CONTACT:
        failures.append('SEC CSP：未設定 SEC_CONTACT，略過')
        return None
    out = {}
    for sym, (name, cik) in CSP.items():
        try:
            facts = get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json', headers=SEC_UA).json()['facts']['us-gaap']
        except Exception as e:  # noqa: BLE001
            failures.append(f'SEC {sym}：{type(e).__name__} {str(e)[:80]}')
            continue
        capex, ocf = pick(facts, CAPEX_TAGS), pick(facts, OCF_TAGS)
        opinc, intr = pick(facts, OPINC_TAGS), pick(facts, INT_TAGS)
        qs = []
        for end in sorted(set(capex) & set(ocf))[-6:]:
            row = {'end': end, 'capex': capex[end] / 1e9, 'ocf': ocf[end] / 1e9}
            row['fcf'] = row['ocf'] - row['capex']
            row['capex_ocf'] = row['capex'] / row['ocf'] * 100 if row['ocf'] else None
            if end in opinc and intr.get(end):
                row['coverage'] = opinc[end] / intr[end]
            qs.append(row)
        for r in qs:  # 年增：找約一年前的季
            prev = [p for p in qs if abs((dt.date.fromisoformat(r['end']) - dt.date.fromisoformat(p['end'])).days - 365) <= 15]
            r['capex_yoy'] = (r['capex'] / prev[0]['capex'] - 1) * 100 if prev and prev[0]['capex'] else None
        if qs:
            out[sym] = {'name': name, 'quarters': qs[-5:],
                        'url': f'https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik:010d}&type=10-Q'}
        time.sleep(0.5)  # SEC 限制每秒 10 次，放寬一點
    return out


# ---------------------------------------------------------------- Polymarket（盡力而為）
@safe('Polymarket 期中選舉')
def odds():
    j = get('https://gamma-api.polymarket.com/public-search',
            params={'q': 'which party will win the house 2026', 'limit_per_type': 8}, headers=UA).json()
    for ev in j.get('events', []):
        title = (ev.get('title') or '')
        if 'house' in title.lower() and ev.get('active') and not ev.get('closed'):
            for m in ev.get('markets', []):
                if 'democrat' in (m.get('question') or '').lower() or 'democrat' in (m.get('groupItemTitle') or '').lower():
                    prices = json.loads(m['outcomePrices']) if isinstance(m.get('outcomePrices'), str) else m.get('outcomePrices')
                    return {'title': title, 'dem_house': float(prices[0]) * 100,
                            'url': f"https://polymarket.com/event/{ev.get('slug', '')}"}
    raise LookupError('找不到眾院控制權市場')


# ---------------------------------------------------------------- 拆彈總表燈號（門檻照簡報第 24 頁）
def lights(ind):
    """status：good 轉佳／neutral 中性／warn 警訊／manual 需人工（無免費資料源）。"""
    rows = []
    f = ind.get('fred', {})
    if 'DGS10' in f:
        v = f['DGS10']['value']
        st = 'good' if v < 5 else 'warn' if v >= 5.3 else 'neutral'
        rows.append({'name': '美國 10 年期殖利率', 'status': st, 'value': f'{v:.2f}%', 'date': f['DGS10']['date'],
                     'rule': '轉佳：回落 5% 以下；減碼：重回 5.3% 以上'})
    if 'BAMLH0A0HYM2' in f:
        h = f['BAMLH0A0HYM2']['history']
        v = f['BAMLH0A0HYM2']['value']
        wk = h[-6][1] if len(h) > 6 else v
        st = 'good' if v < 3.0 else 'warn' if v - wk >= 0.25 else 'neutral'
        rows.append({'name': '高收益債利差（全體代理）', 'status': st, 'value': f'{v * 100:.0f}bp', 'date': f['BAMLH0A0HYM2']['date'],
                     'rule': '轉佳：回落 300bp 以下；警訊：一週擴大 25bp 以上。券商用 AI 專屬指數，此處為全體高收益，口徑不同'})
    fl, fx = ind.get('flows'), f.get('DEXTAUS')
    if fl and fx and len(fx['history']) > 6:
        twd_chg = fx['value'] - fx['history'][-6][1]  # 數字變小＝新台幣升值
        buy = fl['foreign_day'] > 0 and fl['foreign_last3'] > 0
        sell = fl['foreign_day'] < 0 and fl['foreign_last3'] < 0
        st = 'good' if buy and twd_chg <= 0 else 'warn' if (sell and twd_chg > 0) else 'neutral'
        rows.append({'name': '外資動向／新台幣', 'status': st,
                     'value': f"外資單日 {fl['foreign_day']:+.0f} 億、近 3 日 {fl['foreign_last3']:+.0f} 億；匯率 5 日 {twd_chg:+.2f}",
                     'date': fl['date'], 'rule': '轉佳：匯率止貶且外資轉買；警訊：外資賣超且新台幣貶值'})
    cs = ind.get('csp')
    if cs:
        latest = [(s, c['quarters'][-1]) for s, c in cs.items() if c['quarters']]
        up = [s for s, q in latest if (q.get('capex_yoy') or 0) > 0]
        rows.append({'name': 'CSP 資本支出（財報實績）', 'status': 'neutral',
                     'value': f'{len(up)}/{len(latest)} 家最新季 capex 年增', 'date': max(q['end'] for _, q in latest),
                     'rule': '市場看的是下一年度「指引」，財報實績只能確認方向，指引內容需看法說會'})
    rows.append({'name': 'Neocloud 新債發行', 'status': 'manual', 'value': '看下方新聞標題', 'date': '',
                 'rule': '轉佳：以擔保結構成功定價。無免費資料源'})
    rows.append({'name': '州級資料中心政策', 'status': 'manual', 'value': '看下方新聞標題', 'date': '',
                 'rule': '轉佳：2027 會期出現費率與併網規則。無免費資料源'})
    return rows


def main():
    now = dt.datetime.now(TZ)
    today = now.date()
    OUT.mkdir(parents=True, exist_ok=True)
    ind = {'generated_at': now.isoformat(timespec='minutes'), 'fred': fred(today) or {}, 'taiex': taiex(today),
           'flows': flows(today), 'neocloud': neocloud(today) or {}, 'csp': csp() or {}, 'odds': odds()}
    ind['lights'] = lights(ind)
    ind['failures'] = failures
    (OUT / 'latest.json').write_text(json.dumps(ind, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f"指標：FRED {len(ind['fred'])} 項、CSP {len(ind['csp'])} 家、Neocloud {len(ind['neocloud'])} 檔；失敗 {len(failures)} 個")
    for f in failures:
        print('  -', f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
