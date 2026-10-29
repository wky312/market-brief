"""產生 site/live.html：拆彈儀表板（每日自動更新，不經人工審閱）。

輸入：data/indicators/latest.json（fetch_indicators.py）、data/news/latest.json（daily_collect.py）、
      最新的 digests/*.md（Claude routine 寫的每日摘要）
輸出：site/live.html（靜態 HTML，沿用週報的版型）
用法：python scripts/build_live.py
"""
import datetime as dt
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TZ = dt.timezone(dt.timedelta(hours=8))
UP, DOWN, INK, MUTED, NAVY = '#B3261E', '#1E7A46', '#16202B', '#5E6670', '#1F3A5F'  # 漲紅跌綠（台灣慣例）
LIGHT = {  # 燈號避開紅綠，免得和漲跌顏色混淆
    'good': ('轉佳', NAVY, '#FFFFFF', 'none'),
    'neutral': ('中性', '#E8E4D9', INK, 'none'),
    'warn': ('警訊', '#8A4B00', '#FFFFFF', 'none'),
    'manual': ('需人工', '#FFFFFF', MUTED, '1px dashed #9AA3AD'),
}
MONO = "font-family:'IBM Plex Mono',monospace"
SERIF = "font-family:'Noto Serif TC',serif"
TOPIC_ORDER = ['期中選舉與 AI', 'CSP 資本支出', 'Neocloud 與信用', 'AI 信用利差', '美債殖利率', '聯準會', '外資與匯率', '輝達與 AI 供應鏈',
               '半導體關稅', 'CPU', '記憶體', '先進封裝', 'ABF 載板', '銅箔基板', '被動元件', '散熱與液冷', '光通訊']


def e(x):
    return html.escape(str(x), quote=True)


def load(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def signed(v, nd=1, suffix='%'):
    """漲紅跌綠。"""
    color = UP if v > 0 else DOWN if v < 0 else MUTED
    return f'<span style="color:{color}">{v:+.{nd}f}{suffix}</span>'


def spark(points, w=120, h=32):
    vals = [p[1] for p in points][-90:]
    if len(vals) < 2:
        return ''
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1
    pts = ' '.join(f'{i * w / (len(vals) - 1):.1f},{h - 3 - (v - lo) / span * (h - 6):.1f}' for i, v in enumerate(vals))
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="近 90 個交易日走勢" style="display:block">'
            f'<polyline points="{pts}" fill="none" stroke="{NAVY}" stroke-width="1.5" stroke-linejoin="round"/></svg>')


def section(no, title, body, note=''):
    n = f'<p style="font-size:13px;color:{MUTED}">{note}</p>' if note else ''
    return (f'<section style="padding-top:48px;display:flex;flex-direction:column;gap:18px">'
            f'<div style="display:flex;align-items:baseline;gap:14px"><span style="{MONO};font-size:12px;color:{UP};letter-spacing:0.08em">{no:02d}</span>'
            f'<h2 style="{SERIF};font-size:24px;font-weight:700;letter-spacing:0.02em">{e(title)}</h2></div>{n}{body}</section>')


def tag(text, solid=True):
    st = (f'background:#16202B;color:#F3F0E9;padding:1px 6px' if solid else f'border:1px solid #9AA3AD;color:{MUTED};padding:0 6px')
    return f'<span style="{MONO};font-size:11px;line-height:1.4;white-space:nowrap;border-radius:3px;{st}">{e(text)}</span>'


# ---------------------------------------------------------------- 各區塊
def lights_block(ind):
    cards = []
    for r in ind.get('lights', []):
        label, bg, fg, border = LIGHT[r['status']]
        date = f' · {e(r["date"])}' if r.get('date') else ''
        cards.append(
            f'<div style="background:#FFFFFF;padding:20px 20px;display:flex;flex-direction:column;gap:8px">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px">'
            f'<span style="font-size:14.5px;font-weight:700">{e(r["name"])}</span>'
            f'<span style="{MONO};font-size:11.5px;padding:2px 8px;border-radius:3px;background:{bg};color:{fg};border:{border};white-space:nowrap">{label}</span></div>'
            f'<span style="{MONO};font-size:13px">{e(r["value"])}<span style="color:#8793A1">{date}</span></span>'
            f'<span style="font-size:12.5px;color:{MUTED};text-wrap:pretty">{e(r["rule"])}</span></div>')
    grid = (f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:1px;background:#E2DCCF;border:1px solid #E2DCCF">'
            + ''.join(cards) + '</div>')
    return section(1, '追蹤指標總表：機器能判斷的項目', grid,
                   '門檻為本站設定的觀察值，燈號由公開數據依門檻自動判斷，不含人工研判；「需人工」項目沒有免費資料源。')


def card(title, value, sub='', chart='', url=''):
    link = f'<a href="{e(url)}" style="font-size:12px">來源</a>' if url else ''
    return (f'<div style="background:#FFFFFF;padding:20px 20px;display:flex;flex-direction:column;gap:6px">'
            f'<span style="{MONO};font-size:11px;letter-spacing:0.1em;color:#8793A1">{e(title)}</span>'
            f'<span style="{SERIF};font-size:28px;font-weight:700;line-height:1.2">{value}</span>'
            f'<span style="font-size:12.5px;color:{MUTED};text-wrap:pretty">{sub}</span>{chart}{link}</div>')


def numbers_block(ind):
    f, cards = ind.get('fred', {}), []
    if 'DGS10' in f:
        d = f['DGS10']
        real, be = f.get('DFII10'), f.get('T10YIE')
        sub = f'{e(d["date"])}'
        if real and be:
            sub += f'｜實質利率 {real["value"]:.2f}% ＋ 通膨預期 {be["value"]:.2f}%'
        cards.append(card('美國 10 年期殖利率', f'{d["value"]:.2f}%', sub, spark(d['history']), d['url']))
    if 'BAMLH0A0HYM2' in f:
        d = f['BAMLH0A0HYM2']
        cards.append(card('高收益債利差（全體 OAS）', f'{d["value"] * 100:.0f}bp', f'{e(d["date"])}｜券商自編的 AI 專屬利差無免費來源，此為全體高收益代理',
                          spark(d['history']), d['url']))
    t = ind.get('taiex')
    if t:
        cards.append(card('加權指數', f'{t["value"]:,.0f}',
                          f'{e(t["date"])}｜距近 3 個月收盤高點 {t["high"]["value"]:,.0f}（{e(t["high"]["date"])}）{signed(t["drawdown_pct"])}',
                          spark(t['history']), t['url']))
    fl = ind.get('flows')
    if fl:
        cards.append(card(f'外資本月買賣超（{fl["month_days"]} 個交易日）', signed(fl['foreign_month'] / 1, 0, ' 億'),
                          f'{e(fl["date"])}｜單日 {signed(fl["foreign_day"], 0, " 億")}；投信本月 {signed(fl["trust_month"], 0, " 億")}、連買 {fl["trust_streak"]} 日',
                          '', fl['url']))
    if 'DEXTAUS' in f:
        d = f['DEXTAUS']
        cards.append(card('新台幣／美元', f'{d["value"]:.2f}', f'{e(d["date"])}｜數字變大＝新台幣貶值', spark(d['history']), d['url']))
    for sym, n in ind.get('neocloud', {}).items():
        cards.append(card(f'{n["name"]}（{sym}）本月累計', signed(n['mtd_pct']), f'{e(n["date"])}｜收盤 US${n["close"]:.2f}', '', n['url']))
    o = ind.get('odds')
    if o:
        cards.append(card('民主黨拿下眾院（Polymarket）', f'{o["dem_house"]:.0f}%', e(o['title']), '', o['url']))
    if not cards:
        return ''
    grid = (f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:1px;background:#E2DCCF;border:1px solid #E2DCCF">'
            + ''.join(cards) + '</div>')
    return section(2, '關鍵數字', grid, '漲紅跌綠。利率、利差類不上色（上升不等於好或壞）。')


def csp_block(ind):
    cs = ind.get('csp')
    if not cs:
        return ''
    rows = []
    for sym, c in cs.items():
        q = c['quarters'][-1]
        cov = f'{q["coverage"]:.1f} 倍' if q.get('coverage') else '—'
        yoy = signed(q['capex_yoy'], 0) if q.get('capex_yoy') is not None else '—'
        fcf = signed(q['fcf'], 1, '') if q['fcf'] else '0'
        rows.append(f'<tr><td><a href="{e(c["url"])}">{e(c["name"])}</a><br><span style="{MONO};font-size:11px;color:#8793A1">{e(sym)}</span></td>'
                    f'<td>{e(q["end"])}</td><td class="n">{q["capex"]:.1f}</td><td>{yoy}</td><td class="n">{q["ocf"]:.1f}</td>'
                    f'<td class="n">{fcf}</td><td class="n">{q["capex_ocf"]:.0f}%</td><td class="n">{cov}</td></tr>')
    th = ''.join(f'<th>{h}</th>' for h in ('公司', '最新季', 'Capex', 'Capex 年增', '營運現金流', '自由現金流', 'Capex／OCF', '利息保障*'))
    table = (f'<div style="overflow-x:auto"><table class="t"><thead><tr>{th}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
             f'<p style="font-size:12.5px;color:{MUTED}">單位：十億美元，單一季度。資料：SEC EDGAR XBRL（10-Q／10-K）{tag("一手")}。'
             f'自由現金流＝營運現金流 − 購置不動產設備（不含融資租賃）。*利息保障＝營業利益 ÷ 利息費用，各公司標籤口徑不同，僅供試算。'
             f'各家會計年度不同，「最新季」並不對齊。Oracle 以 8/31 止的季度為準。</p>')
    return section(3, 'CSP 資本支出與現金流', table,
                   '市場關注點：CSP 的 capex 占營運現金流比重逼近 100%，自由現金流轉負。這裡是財報實績，不是未來年度指引。')


def render_md(text):
    """每日摘要的極簡 Markdown：標題、清單、**粗體**、`行內碼`。"""
    def inline(s):
        s = e(s)
        s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
        return re.sub(r'`(.+?)`', rf'<code style="{MONO};font-size:12.5px">\1</code>', s)
    out, items, ordered = [], [], False

    def flush():
        nonlocal items
        if items:
            tg = 'ol' if ordered else 'ul'
            out.append(f'<{tg} style="padding-left:1.4em;display:flex;flex-direction:column;gap:10px">' + ''.join(f'<li>{i}</li>' for i in items) + f'</{tg}>')
            items = []
    for line in text.splitlines():
        m_o, m_u = re.match(r'\s*\d+\.\s+(.*)', line), re.match(r'\s*[-*]\s+(.*)', line)
        if m_o or m_u:
            if items and ordered != bool(m_o):
                flush()
            ordered = bool(m_o)
            items.append(inline((m_o or m_u).group(1)))
            continue
        flush()
        if line.startswith('# '):
            continue
        if line.startswith('## '):
            out.append(f'<h3 style="{SERIF};font-size:17px;font-weight:700;margin-top:6px">{inline(line[3:])}</h3>')
        elif line.strip():
            out.append(f'<p style="font-size:13px;color:{MUTED}">{inline(line)}</p>')
    flush()
    return '\n'.join(out)


def digest_block():
    files = sorted((ROOT / 'digests').glob('????-??-??.md'))
    if not files:
        return ''
    f = files[-1]
    warn = (f'<p style="font-size:13px;padding:10px 14px;background:#FBF3E4;border-left:3px solid #8A4B00">'
            f'AI 整理、<strong>未經人工審閱</strong>。由 Claude 讀當日自動收集的資料後撰寫，來源等級標示沿用週報規則；引用前請回到原始來源核對。</p>')
    body = f'<div style="display:flex;flex-direction:column;gap:14px;font-size:14.5px">{render_md(f.read_text(encoding="utf-8"))}</div>'
    return section(4, f'每日摘要 · {f.stem}', warn + body)


def news_block(news):
    items = news.get('items', [])
    if not items:
        return ''
    by = {}
    for it in items:
        by.setdefault(it['topic'], []).append(it)
    blocks = []
    for topic in sorted(by, key=lambda t: TOPIC_ORDER.index(t) if t in TOPIC_ORDER else 99):
        lis = []
        for it in sorted(by[topic], key=lambda i: i['time'], reverse=True)[:6]:
            head, _, tail = it['title'].rpartition(' - ')  # Google News 標題尾巴會重複媒體名，已另外顯示
            if head and tail.strip() == it['source']:
                it = {**it, 'title': head}
            src = f' <span style="color:#8793A1;font-size:12px">{e(it["source"])}</span>' if it['source'] else ''
            en = ' ' + tag('EN', False) if it['lang'] == 'en' else ''
            lis.append(f'<li style="margin:6px 0"><a href="{e(it["url"])}">{e(it["title"])}</a>{src}{en}</li>')
        blocks.append(f'<div style="background:#FFFFFF;padding:20px"><h3 style="font-size:14px;font-weight:700;margin-bottom:6px">{e(topic)}</h3>'
                      f'<ul style="padding-left:1.1em;font-size:13.5px">{"".join(lis)}</ul></div>')
    grid = (f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:1px;background:#E2DCCF;border:1px solid #E2DCCF">'
            + ''.join(blocks) + '</div>')
    return section(5, '新聞標題', grid, f'Google News 搜尋結果，只有標題，未讀內文 {tag("二手", False)}。涵蓋 Neocloud 發債、州級資料中心政策等無免費資料源的項目；每日多次更新。')


def sources_block(ind):
    li = ''.join(f'<li>{x}</li>' for x in (
        '<a href="https://fred.stlouisfed.org/">FRED（聖路易 Fed）</a>：美債殖利率、實質利率、通膨預期、高收益債 OAS、Baa、新台幣、M2、銀行信貸',
        '<a href="https://www.twse.com.tw/zh/">證交所</a>：加權指數、三大法人買賣超（外資含外資自營商）',
        '<a href="https://www.sec.gov/edgar/sec-api-documentation">SEC EDGAR XBRL</a>：微軟、Alphabet、亞馬遜、Meta、甲骨文的 capex、營運現金流、利息',
        '<a href="https://finance.yahoo.com/">Yahoo Finance</a>：CoreWeave、Nebius、IREN 股價',
        '<a href="https://polymarket.com/">Polymarket</a>：期中選舉預測市場（盡力而為，抓不到就不顯示）',
        '<a href="https://news.google.com/">Google News</a>：新聞標題'))
    fails = ind.get('failures') or []
    fail = (f'<p style="font-size:12.5px;color:#8A4B00">本次更新有 {len(fails)} 個來源未取得，對應區塊可能顯示上次資料或被省略。</p>' if fails else '')
    body = (f'<ul style="padding-left:1.2em;font-size:13.5px;display:flex;flex-direction:column;gap:6px">{li}</ul>{fail}'
            f'<p style="font-size:12.5px;color:{MUTED}">券商與研究機構付費報告中的數字'
            f'（BOM 成本、交期、回收期、資金缺口、預估 EPS 等）沒有公開 API，不在本頁自動更新範圍。</p>')
    return section(6, '資料來源與口徑', body)


def main():
    ind = load(ROOT / 'data' / 'indicators' / 'latest.json', {})
    news = load(ROOT / 'data' / 'news' / 'latest.json', {})
    now = dt.datetime.now(TZ)
    gen = ind.get('generated_at', '')[:16].replace('T', ' ') or '—'
    ngen = news.get('generated_at', '')[:16].replace('T', ' ') or '—'
    body = ''.join((lights_block(ind), numbers_block(ind), csp_block(ind), digest_block(), news_block(news), sources_block(ind)))
    page = f'''<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#16202B">
<meta name="description" content="AI 資本循環儀表板：每日自動更新的公開數據、新聞標題與 AI 整理摘要。">
<title>AI 資本循環儀表板</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Noto+Sans+TC:wght@400;500;700&family=Noto+Serif+TC:wght@600;700&display=swap">
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#F3F0E9;color:{INK};font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei",system-ui,sans-serif;font-size:15px;line-height:1.8;-webkit-font-smoothing:antialiased}}
h1,h2,h3,p,ul,ol{{margin:0}}
a{{color:{NAVY};text-decoration:underline;text-decoration-color:#B9C4D2;text-underline-offset:3px}}
a:hover{{color:{UP};text-decoration-color:{UP}}}
a:focus-visible{{outline:2px solid {NAVY};outline-offset:3px;border-radius:2px}}
:root{{color-scheme:light}}
html{{-webkit-text-size-adjust:100%}}
table.t{{width:100%;border-collapse:collapse;font-size:13.5px;min-width:640px}}
table.t th{{text-align:left;font-weight:500;{MONO};font-size:11px;letter-spacing:0.06em;color:#8793A1;padding:8px 10px;border-bottom:1px solid #E2DCCF;white-space:nowrap}}
table.t td{{padding:10px;border-bottom:1px solid #EFEBE0;vertical-align:top;white-space:nowrap}}
table.t td.n{{{MONO}}}
@media (max-width:560px){{table.t{{min-width:0;font-size:12.5px}}table.t th,table.t td{{padding:8px 5px}}}}
@media print{{body{{background:#fff}}}}
</style>
</head>
<body>
<div style="min-height:100vh;padding:48px 20px 72px;display:flex;justify-content:center">
<article style="width:100%;max-width:880px;background:#FFFFFF;border:1px solid #E2DCCF;box-shadow:0 1px 2px rgba(22,32,43,0.04),0 12px 40px rgba(22,32,43,0.06)">
  <header style="background:#16202B;color:#F3F0E9;padding:40px clamp(24px,6vw,64px) 44px;display:flex;flex-direction:column;gap:24px">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;{MONO};font-size:11.5px;letter-spacing:0.14em;text-transform:uppercase;color:#A9B3BF;padding-bottom:18px;border-bottom:1px solid #2E3A48">
      <span>Daily Dashboard</span><a href="/" style="color:#D6DCE3">← 最新週報</a>
    </div>
    <h1 style="{SERIF};font-weight:700;font-size:clamp(34px,6vw,52px);line-height:1.2;letter-spacing:0.02em">AI 資本循環儀表板</h1>
    <p style="font-size:16px;line-height:1.85;color:#D6DCE3;max-width:38em;text-wrap:pretty">把市場擔心的幾件事（選舉與政策、資金缺口、信用利差、產業景氣）拆成可追蹤的公開指標。全頁由機器每日多次自動更新，沒有人工審閱；數字以各來源原始頁面為準。</p>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:20px;padding-top:22px;border-top:1px solid #2E3A48;font-size:13px">
      <div style="display:flex;flex-direction:column;gap:2px"><span style="{MONO};font-size:11px;letter-spacing:0.1em;color:#8793A1">指標更新（台北）</span><span style="{MONO}">{e(gen)}</span></div>
      <div style="display:flex;flex-direction:column;gap:2px"><span style="{MONO};font-size:11px;letter-spacing:0.1em;color:#8793A1">新聞更新（台北）</span><span style="{MONO}">{e(ngen)}</span></div>
      <div style="display:flex;flex-direction:column;gap:2px"><span style="{MONO};font-size:11px;letter-spacing:0.1em;color:#8793A1">頁面產生</span><span style="{MONO}">{now:%Y-%m-%d %H:%M}</span></div>
    </div>
  </header>
  <div style="padding:8px clamp(24px,6vw,64px) 56px;display:flex;flex-direction:column">
{body}
  </div>
  <footer style="background:#F3F0E9;border-top:1px solid #E2DCCF;padding:24px clamp(24px,6vw,64px) 28px;display:flex;flex-direction:column;gap:6px;font-size:12px;line-height:1.75;color:{MUTED}">
    <span style="{MONO};font-size:11px;letter-spacing:0.12em;color:{INK};margin-bottom:4px">免責聲明</span>
    <p>本頁為公開資訊的自動彙整，不構成投資建議、買賣邀約或任何報酬保證。燈號與摘要為機器依固定門檻或 AI 整理產生，未經人工審閱，可能有誤或延遲。</p>
  </footer>
</article>
</div>
</body>
</html>
'''
    out = ROOT / 'site' / 'live.html'
    out.write_text(page, encoding='utf-8')
    print(f'{out.name}: {len(page):,} bytes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
