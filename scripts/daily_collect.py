"""每日收集：官方公告、台股行情、媒體標題 → inbox/YYYY-MM-DD.md

設計原則
- 只收集、不判斷：不用 AI，不改寫，每條都附來源連結。
- 一手（官方）與二手（媒體標題）分區，媒體只收標題，不讀內文。
- 每個來源獨立 try/except；失敗會列在檔尾，不會讓整份失敗。
- 同一天重跑會覆蓋同一個檔案。

來源
  Fed 新聞稿 RSS、SEC EDGAR（8-K／6-K）、證交所與櫃買中心的重大訊息與行情（開放資料）、Google News RSS（標題）
用法：python scripts/daily_collect.py [YYYY-MM-DD]
"""
import datetime as dt
import html
import os
import pathlib
import re
import sys
import time
import urllib.parse

import requests
from defusedxml import ElementTree as ET  # 第三方 RSS，避免 XML 實體攻擊

ROOT = pathlib.Path(__file__).resolve().parent.parent
INBOX = ROOT / 'inbox'
TZ = dt.timezone(dt.timedelta(hours=8))
UA = {'User-Agent': 'Mozilla/5.0 (market-brief personal research; github.com/wky312/market-brief)'}
# SEC 規定使用者代理必須帶真實聯絡 email；沒設定 SEC_CONTACT 就不啟用 SEC 區塊（不會送出任何個人資料）
SEC_CONTACT = os.environ.get('SEC_CONTACT', '').strip()
SEC_UA = {'User-Agent': 'market-brief personal research %s' % SEC_CONTACT, 'Accept-Encoding': 'gzip, deflate'}
LOOKBACK_DAYS = 3

# 追蹤名單：台廠（與 fetch_tw_supply_chain.py 一致）加上幾家指標公司
TW_WATCH = {
    '3037': '欣興', '8046': '南電', '3189': '景碩', '2383': '台光電', '6274': '台燿', '6213': '聯茂',
    '2327': '國巨', '2492': '華新科', '6173': '信昌電', '3017': '奇鋐', '3324': '雙鴻', '3653': '健策', '8996': '高力',
    '2330': '台積電', '2454': '聯發科', '3711': '日月光投控', '2317': '鴻海', '2382': '廣達', '6669': '緯穎', '3231': '緯創',
}
SEC_WATCH = {  # CIK: 名稱
    '0001045810': 'NVIDIA', '0000002488': 'AMD', '0000050863': 'Intel', '0000723125': 'Micron',
    '0001973239': 'Arm', '0001058057': 'Marvell', '0001730168': 'Broadcom', '0001046179': 'TSMC',
}
NEWS_QUERIES = [
    ('輝達與 AI 供應鏈', '輝達 供應鏈'), ('半導體關稅', '半導體 關稅'), ('聯準會', '聯準會 升息'),
    ('CPU', '伺服器 CPU Intel AMD Arm'), ('記憶體', 'DRAM HBM 記憶體 報價'), ('先進封裝', 'CoWoS 先進封裝'),
    ('ABF 載板', 'ABF 載板'), ('銅箔基板', '銅箔基板 CCL 漲價'), ('被動元件', 'MLCC 被動元件 漲價'),
    ('散熱與液冷', '液冷 散熱 AI 伺服器'), ('光通訊', 'CPO 光通訊 矽光子'),
    # 拆彈儀表板（復華 00418A〈拆彈行動〉四顆未爆彈）：選舉、資金缺口、信用利差
    ('期中選舉與 AI', '期中選舉 AI 資料中心'), ('CSP 資本支出', '資本支出 微軟 Google 亞馬遜 Meta 財報'),
    ('Neocloud 與信用', 'CoreWeave 債券 殖利率'), ('AI 信用利差', 'AI 高收益債 利差 信用風險'),
    ('外資與匯率', '外資 賣超 新台幣'), ('美債殖利率', '美國 10年期 公債殖利率'),
]
# 英文來源補一手觀察不到的國際新聞：(主題, 查詢)
NEWS_QUERIES_EN = [
    ('期中選舉與 AI', 'midterm elections data center AI'), ('CSP 資本支出', 'hyperscaler capex guidance 2027'),
    ('Neocloud 與信用', 'CoreWeave bonds neocloud financing'), ('AI 信用利差', 'AI debt credit spreads high yield'),
    ('美債殖利率', 'Treasury yields 10-year'), ('聯準會', 'FOMC decision Fed'),
]
NEWS_ITEMS = []  # 結構化輸出，給網頁用；與 inbox 的 Markdown 內容相同

failures = []


def get(url, retries=3, **kw):
    """GET；連線類錯誤重試（櫃買中心偶爾重置連線）。HTTP 錯誤不重試。"""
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


def get_json(url, tries=3, **kw):
    """取 JSON；傳輸中被截斷（JSON 不完整）時重試。"""
    last = None
    for i in range(tries):
        try:
            return get(url, **kw).json()
        except ValueError as e:
            last = e
            time.sleep(2 * (i + 1))
    raise last


def clean(text):
    """解 HTML 實體、壓掉換行與多餘空白。"""
    return re.sub(r'\s+', ' ', html.unescape(text or '')).strip()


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


def roc(d):
    """民國日期 1150923 → 2026-09-23；格式不符就原樣回傳。"""
    d = str(d or '').strip()
    return f'{int(d[:-4]) + 1911}-{d[-4:-2]}-{d[-2:]}' if re.fullmatch(r'\d{6,7}', d) else d


def num2(x, sign=False):
    try:
        return f'{float(x):{"+" if sign else ""}.2f}'
    except (TypeError, ValueError):
        return str(x)


def md_link(text, url):
    text = re.sub(r'[\[\]\n\r]+', ' ', html.unescape(text)).strip()
    return f'[{text}]({url})'


def parse_dt(s):
    """RSS／Atom 日期 → aware datetime；失敗回 None。"""
    from email.utils import parsedate_to_datetime
    try:
        return parsedate_to_datetime(s)
    except (TypeError, ValueError):
        pass
    try:
        return dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- 官方公告
@safe('Fed 新聞稿')
def fed(since):
    root = ET.fromstring(get('https://www.federalreserve.gov/feeds/press_all.xml', headers=UA).content)
    out = []
    for it in root.iter('item'):
        d = parse_dt(it.findtext('pubDate'))
        if d and d >= since:
            out.append(f"- {d.astimezone(TZ):%m/%d} {md_link(it.findtext('title'), it.findtext('link'))}")
    return out


@safe('SEC EDGAR')
def sec(since):
    if not SEC_CONTACT:
        return ['未啟用：需要設定環境變數 `SEC_CONTACT`（SEC 規定存取時要附聯絡 email）。']
    out = []
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    for cik, name in SEC_WATCH.items():
        for form in ('8-K', '6-K'):
            url = ('https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=%s&type=%s&dateb=&owner=include&count=10&output=atom'
                   % (cik, form))
            try:
                root = ET.fromstring(get(url, headers=SEC_UA).content)
            except Exception as e:  # noqa: BLE001
                failures.append(f'SEC {name} {form}：{type(e).__name__} {str(e)[:80]}')
                continue
            for e in root.findall('a:entry', ns):
                d = parse_dt(e.findtext('a:updated', namespaces=ns))
                if d and d >= since:
                    title = e.findtext('a:title', namespaces=ns) or form
                    link = e.find('a:link', ns).get('href')
                    summ = re.sub(r'<[^>]+>', ' ', e.findtext('a:summary', namespaces=ns) or '')
                    summ = re.sub(r'\s+', ' ', html.unescape(summ)).strip()[:110]
                    out.append(f"- {d.astimezone(TZ):%m/%d} **{name}** {md_link(title, link)} {summ}")
    return out


@safe('台廠重大訊息')
def mops(today):
    out = []
    for market, url in (('上市', 'https://openapi.twse.com.tw/v1/opendata/t187ap04_L'),
                        ('上櫃', 'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap04_O')):
        try:
            rows = get_json(url, headers=UA)
        except Exception as e:  # noqa: BLE001
            failures.append(f'重大訊息（{market}）：{type(e).__name__} {str(e)[:80]}')
            continue
        for r in rows:
            code = r.get('公司代號') or r.get('SecuritiesCompanyCode') or r.get('Code')
            if code in TW_WATCH:
                day = r.get('發言日期') or r.get('Date') or ''
                subj = clean(r.get('主旨 ') or r.get('主旨') or r.get('Subject'))
                out.append(f"- {roc(day)} **{TW_WATCH[code]}（{code}）** {subj[:120]}")
    return out


# ---------------------------------------------------------------- 台股行情
@safe('台股行情')
def market():
    # 改用 FMTQIK 時間序列（取最後一筆＝最近交易日），比 exchangeReport/MI_INDEX 這種「當日快照」端點更新更即時、
    # 不會卡在快取的舊交易日（2026-09-25~09-30 的自動收集都因此連續回報 9/24 的舊值，W40 手動查證才發現）。
    out = []
    j = get_json('https://www.twse.com.tw/rwd/zh/afterTrading/FMTQIK?response=json', headers=UA)
    rows = j.get('data') or []
    if rows:
        date, _shares, _amt, _cnt, close, chg = rows[-1]
        date = date.replace('/', '')
        chg_f = float(chg.replace(',', ''))
        pct = chg_f / (float(close.replace(',', '')) - chg_f) * 100
        out.append(f"- 加權指數 **{close}**（{chg_f:+.2f}，{pct:+.2f}%），資料日 {roc(date)}")
    return out


@safe('三大法人')
def institutional(day):
    for back in range(0, 6):
        d = day - dt.timedelta(days=back)
        j = get('https://www.twse.com.tw/rwd/zh/fund/BFI82U',
                params={'dayDate': d.strftime('%Y%m%d'), 'type': 'day', 'response': 'json'}, headers=UA).json()
        if j.get('stat') == 'OK' and j.get('data'):
            out = [f'三大法人買賣超（{d}，證交所）：']
            for name, _buy, _sell, diff in j['data']:
                val = float(diff.replace(',', '')) / 1e8
                out.append(f'- {name}：{val:+.1f} 億元')
            return out
    return ['近 6 天無三大法人資料。']


@safe('追蹤名單收盤')
def closes():
    out = []
    quotes = {}
    for url, kind in (('https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL', 'twse'),
                      ('https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes', 'tpex')):
        try:
            for r in get_json(url, headers=UA):
                c = r.get('Code') or r.get('SecuritiesCompanyCode')
                if c in TW_WATCH:
                    quotes[c] = (r.get('ClosingPrice') or r.get('Close'), r.get('Change'))
        except Exception as e:  # noqa: BLE001
            failures.append(f'收盤價（{kind}）：{type(e).__name__} {str(e)[:80]}')
    for c, name in TW_WATCH.items():
        if c in quotes:
            out.append(f'| {name}（{c}） | {num2(quotes[c][0])} | {num2(quotes[c][1], sign=True)} |')
    if out:
        return ['| 公司 | 收盤 | 漲跌 |', '|---|---|---|'] + out
    return out


# ---------------------------------------------------------------- 媒體標題
@safe('Google News')
def news(since):
    out = []
    seen = set()
    jobs = [(label, q, 'zh') for label, q in NEWS_QUERIES] + [(label, q, 'en') for label, q in NEWS_QUERIES_EN]
    for label, q, lang in jobs:
        url = ('https://news.google.com/rss/search?q=%s&hl=zh-TW&gl=TW&ceid=TW:zh-Hant' if lang == 'zh'
               else 'https://news.google.com/rss/search?q=%s&hl=en-US&gl=US&ceid=US:en') % urllib.parse.quote(q + ' when:2d')
        try:
            root = ET.fromstring(get(url, headers=UA).content)
        except Exception as e:  # noqa: BLE001
            failures.append(f'Google News「{label}」：{type(e).__name__} {str(e)[:80]}')
            continue
        items = []
        for it in root.iter('item'):
            title = html.unescape(it.findtext('title') or '')
            if title in seen:
                continue
            seen.add(title)
            d = parse_dt(it.findtext('pubDate'))
            if d and d < since:
                continue
            items.append(f"- {md_link(title, it.findtext('link'))}")
            NEWS_ITEMS.append({'topic': label, 'lang': lang, 'title': title, 'url': it.findtext('link'),
                               'source': clean(it.findtext('source')), 'time': d.astimezone(TZ).isoformat(timespec='minutes') if d else ''})
            if len(items) >= 6:
                break
        if items:
            out.append(f'### {label}')
            out.extend(items)
    return out


def section(title, lines, empty='今日無資料。'):
    return [f'## {title}', ''] + (lines if lines else [empty]) + ['']


def main():
    now = dt.datetime.now(TZ)
    day = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else now.date()
    since = dt.datetime.combine(day, dt.time(0), TZ) - dt.timedelta(days=LOOKBACK_DAYS - 1)
    weekday = '一二三四五六日'[day.weekday()]

    lines = [f'# 每日收集 {day}（週{weekday}）', '',
             '> 自動產生，**未經人工查證**。只收集、不判斷。官方公告為一手；媒體標題為二手，只有標題，未讀內文。',
             f'> 回看 {LOOKBACK_DAYS} 天；產生時間 {now:%Y-%m-%d %H:%M}（台北）。', '']

    lines += ['## 一、官方公告（一手）', '']
    for title, data in (('Fed 新聞稿', fed(since)), ('SEC 8-K／6-K（NVIDIA、AMD、Intel、Micron、Arm、Marvell、Broadcom、TSMC）', sec(since)),
                        ('台廠重大訊息（追蹤名單，證交所與櫃買中心當日公告）', mops(day))):
        lines += [f'### {title}', ''] + (data if data else ['無。']) + ['']

    lines += section('二、台股市場（一手：證交所、櫃買中心）',
                     (market() or []) + [''] + (institutional(day) or []) + [''] + (closes() or []),
                     '非交易日或資料尚未公布。')
    lines += section('三、媒體標題（二手，僅標題）', news(since))

    if failures:
        lines += ['## 來源失敗', ''] + [f'- {f}' for f in failures] + ['']

    if NEWS_ITEMS:  # 抓不到新聞時保留上一份，不要用空檔覆蓋
        import json
        (ROOT / 'data' / 'news').mkdir(parents=True, exist_ok=True)
        (ROOT / 'data' / 'news' / 'latest.json').write_text(
            json.dumps({'generated_at': f'{now:%Y-%m-%dT%H:%M}', 'items': NEWS_ITEMS}, ensure_ascii=False, indent=1), encoding='utf-8')
    INBOX.mkdir(exist_ok=True)
    path = INBOX / f'{day}.md'
    path.write_text('\n'.join(lines), encoding='utf-8')
    print(f'{path.name}: {len(lines)} 行；失敗來源 {len(failures)} 個')
    for f in failures:
        print('  -', f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
