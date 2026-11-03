"""抓台灣 AI 供應鏈追蹤名單的官方月營收與財報。

資料來源（一手）：證交所、櫃買中心開放資料（公開資訊觀測站彙總）
  月營收   t187ap05_L（上市）／mopsfin_t187ap05_O（上櫃）
  損益表   t187ap06_L_ci（上市）／mopsfin_t187ap06_O_ci（上櫃）

注意：損益表是「年度累計」。季別=2 代表 1–6 月累計，不是單季。
單位：兩份資料的營業收入都是千元，本腳本轉成億元。

用法：python scripts/fetch_tw_supply_chain.py
輸出：data/tw-supply-chain/YYYYMM.json 與 latest.json（YYYYMM 為月營收所屬西元年月）
"""
import json
import pathlib
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'tw-supply-chain'

# 代號: (名稱, 主題)
WATCHLIST = {
    '3037': ('欣興', 'ABF 載板'), '8046': ('南電', 'ABF 載板'), '3189': ('景碩', 'ABF 載板'),
    '2383': ('台光電', '銅箔基板'), '6274': ('台燿', '銅箔基板'), '6213': ('聯茂', '銅箔基板'),
    '2327': ('國巨', '被動元件'), '2492': ('華新科', '被動元件'), '6173': ('信昌電', '被動元件'),
    '3017': ('奇鋐', '散熱'), '3324': ('雙鴻', '散熱'), '3653': ('健策', '散熱'), '8996': ('高力', '散熱'),
}

REVENUE = {
    '上市': 'https://openapi.twse.com.tw/v1/opendata/t187ap05_L',
    '上櫃': 'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O',
}
INCOME = {
    '上市': 'https://openapi.twse.com.tw/v1/opendata/t187ap06_L_ci',
    '上櫃': 'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap06_O_ci',
}


def get(url):
    r = requests.get(url, timeout=60, headers={'Accept': 'application/json', 'User-Agent': 'Mozilla/5.0'})
    r.raise_for_status()
    return r.json()


def num(x):
    try:
        return float(str(x).replace(',', ''))
    except (TypeError, ValueError):
        return None


def code_of(row):
    return row.get('公司代號') or row.get('SecuritiesCompanyCode')


def index(sources):
    """回傳 {代號: (市場, row)}，只保留追蹤名單。"""
    found = {}
    for market, url in sources.items():
        for row in get(url):
            c = code_of(row)
            if c in WATCHLIST:
                found[c] = (market, row)
    return found


def main():
    rev = index(REVENUE)
    inc = index(INCOME)
    companies = {}
    ym = None
    for code, (name, theme) in WATCHLIST.items():
        item = {'name': name, 'theme': theme}
        if code in rev:
            market, r = rev[code]
            item['market'] = market
            ym_roc = r['資料年月']  # 例如 11508
            # 上市與上櫃公布月份可能不同步（月初到 10 日前各自更新）：每家用自己那筆的年月，檔名才用第一家的
            own_ym = f"{int(ym_roc[:-2]) + 1911}{ym_roc[-2:]}"
            ym = ym or own_ym
            item['revenue'] = {
                'ym': own_ym,
                'month_bn': round(num(r['營業收入-當月營收']) / 1e5, 2),   # 千元 → 億元
                'mom_pct': round(num(r['營業收入-上月比較增減(%)']), 2),
                'yoy_pct': round(num(r['營業收入-去年同月增減(%)']), 2),
                'ytd_bn': round(num(r['累計營業收入-當月累計營收']) / 1e5, 2),
                'ytd_yoy_pct': round(num(r['累計營業收入-前期比較增減(%)']), 2),
                'note': (r.get('備註') or '').strip(),
                'published': r['出表日期'],
            }
        if code in inc:
            market, r = inc[code]
            season = int(r.get('季別') or r.get('Season'))
            fin_rev = num(r['營業收入'])
            gross = num(r['營業毛利（毛損）淨額'])
            op = num(r['營業利益（損失）'])
            item['income_ytd'] = {
                'year': int(r.get('年度') or r.get('Year')) + 1911,
                'season': season,                      # 累計到第幾季
                'months_covered': season * 3,
                'revenue_bn': round(fin_rev / 1e5, 2),
                'gross_margin_pct': round(gross / fin_rev * 100, 2),
                'op_margin_pct': round(op / fin_rev * 100, 2),
                'eps': num(r['基本每股盈餘（元）']),
                'published': r.get('出表日期') or r.get('Date'),
            }
            # 財報期間之後的月均營收 vs 財報期間月均（衡量加速或放緩）
            rv = item.get('revenue')
            if rv:
                month = int(rv['ym'][4:])
                extra_m = month - season * 3
                if extra_m > 0:
                    after = rv['ytd_bn'] - item['income_ytd']['revenue_bn']
                    item['recent_vs_ytd_avg_pct'] = round(
                        (after / extra_m) / (item['income_ytd']['revenue_bn'] / (season * 3)) * 100 - 100, 1)
        companies[code] = item

    missing = [c for c, v in companies.items() if 'revenue' not in v or 'income_ytd' not in v]
    payload = {'source': '證交所、櫃買中心開放資料', 'ym': ym, 'companies': companies}
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=1)
    (OUT / f'{ym}.json').write_text(text, encoding='utf-8')
    (OUT / 'latest.json').write_text(text, encoding='utf-8')
    print(f'{ym}: {len(companies)} 家；缺資料：{missing or "無"}')
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
