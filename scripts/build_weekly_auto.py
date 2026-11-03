"""自動週報：每天由 Actions 產生 site/YYYY-Www.html（上週與本週），不經人工審閱。

內容全由程式彙整，沒有手寫判斷：
  數字：data/indicators（證交所、FRED）與 flows.json
  每日摘要：digests/*.md（Claude routine 每天 06:00 寫的 AI 摘要）
  新聞標題：inbox/*.md（Google News 標題，二手）
  月營收：data/tw-supply-chain/latest.json（開放資料）
  行事曆：kb/risks/calendar.md（人工維護，可能過時）
規則：
  - 已有檔案但沒有 AUTO_MARK 的頁面（人工做的週報）一律不覆蓋。
  - site/index.html 指向最新一期：本週已有 2 個以上交易日用本週，否則用上週。
用法：python scripts/build_weekly_auto.py [--today YYYY-MM-DD]
"""
import datetime as dt
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_weekly as bw  # noqa: E402
from build_live import render_md  # noqa: E402

AUTO_MARK = '<!-- auto-weekly -->'
ARCHIVE_MARK = '<!-- archive -->'
TZ = dt.timezone(dt.timedelta(hours=8))
SITE = ROOT / 'site'
RED, GREEN, MUTED, BLUE, MONO = bw.RED, bw.GREEN, bw.MUTED, bw.BLUE, bw.MONO
WD = '一二三四五六日'


def load(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def label_of(monday):
    y, w, _ = monday.isocalendar()
    return f'{y}-W{w:02d}'


def md(d):
    return f'{d.month}/{d.day}'


def at_or_before(series, day):
    """series：[(YYYY-MM-DD, value)] 升冪；回傳 day（含）以前最後一筆。"""
    last = None
    for k, v in series:
        if k <= day:
            last = (k, v)
    return last


def signed(v, nd=1, suffix=''):
    color = RED if v > 0 else GREEN if v < 0 else MUTED
    return f'<span style="color:{color}">{v:+,.{nd}f}{suffix}</span>'


# ---------------------------------------------------------------- 數字
def numbers(mon, sun, ind, flows):
    tx = sorted(ind.get('taiex', {}).get('history', []))
    days = [(k, v) for k, v in tx if mon.isoformat() <= k <= sun.isoformat()]
    if not days:
        return None
    prev = at_or_before(tx, (mon - dt.timedelta(days=1)).isoformat())
    last = days[-1]
    rows = []
    chg = f'{signed(last[1] - prev[1], 2)}（{signed((last[1] / prev[1] - 1) * 100, 2, "%")}）對上週收盤' if prev else ''
    rows.append(('加權指數收盤', f'{last[1]:,.2f}', chg, md(dt.date.fromisoformat(last[0])), '一手'))
    hi, lo = max(days, key=lambda x: x[1]), min(days, key=lambda x: x[1])
    rows.append(('本週收盤高／低', f'{hi[1]:,.0f} ／ {lo[1]:,.0f}', f'高點 {md(dt.date.fromisoformat(hi[0]))}、低點 {md(dt.date.fromisoformat(lo[0]))}', '', '一手'))
    fd = [(k, v) for k, v in sorted(flows.items()) if v and mon.isoformat() <= k <= sun.isoformat()]
    if fd:
        tot = sum(v['total'] for _, v in fd)
        fo = sum(v['foreign'] for _, v in fd)
        tr = sum(v['trust'] for _, v in fd)
        rows.append((f'三大法人買賣超（{len(fd)} 日合計）', f'{tot:+,.0f} 億元', f'外資 {signed(fo, 0)}、投信 {signed(tr, 0)}', md(dt.date.fromisoformat(fd[-1][0])), '一手'))
        big = max(fd, key=lambda x: abs(x[1]['total']))
        rows.append(('單日最大買賣超', f'{big[1]["total"]:+,.0f} 億元', f'外資 {signed(big[1]["foreign"], 0)}', md(dt.date.fromisoformat(big[0])), '一手'))
    fred = ind.get('fred', {})
    for sid, label, unit, scale, nd in (('DGS10', '美國 10 年期公債殖利率', '%', 100, 2), ('BAMLH0A0HYM2', '高收益債利差（全體 OAS）', '%', 100, 2),
                                         ('DEXTAUS', '新台幣／美元', '', 1, 2)):
        if sid not in fred:
            continue
        h = fred[sid]['history']
        cur = at_or_before(h, sun.isoformat())
        pv = at_or_before(h, (mon - dt.timedelta(days=1)).isoformat())
        if not cur or cur[0] < mon.isoformat():
            continue
        d = f'較上週 {(cur[1] - pv[1]) * scale:+.0f}bp' if pv and scale == 100 else (f'較上週 {cur[1] - pv[1]:+.2f}' if pv else '')
        rows.append((label, f'{cur[1]:.{nd}f}{unit}', d, md(dt.date.fromisoformat(cur[0])), '一手'))
    return dict(rows=rows, last=last, prev=prev, ndays=len(days), fd=fd, tot=sum(v['total'] for _, v in fd) if fd else None)


def numbers_block(n, partial):
    sec = dict(numbers=n['rows'], numbers_note=(
        '加權指數與三大法人取自證交所；利率與匯率取自 FRED（日期為美國交易日，會比台股晚一天）。漲紅跌綠；利率、利差不上色。'
        + ('本週尚在進行中，數字會隨每日更新。' if partial else '')))
    return bw.sec_numbers(sec).replace('>02</span>', '>01</span>', 1).replace('本週關鍵數字', '本週數字（機器彙整）')


# ---------------------------------------------------------------- 每日摘要
def digests_block(mon, sun):
    parts = []
    files = [f for f in sorted((ROOT / 'digests').glob('????-??-??.md')) if mon <= dt.date.fromisoformat(f.stem) <= sun]
    for f in files:
        txt = f.read_text(encoding='utf-8')
        m = re.search(r'## 今天值得注意\n(.*?)(?=\n## |\Z)', txt, re.S)
        body = m.group(1).strip() if m else ''
        if not body or '今日無新資料' in body:
            continue
        d = dt.date.fromisoformat(f.stem)
        parts.append((d, body))
    if not parts:
        return ''
    items = []
    for i, (d, body) in enumerate(reversed(parts)):
        items.append(f'<details{" open" if i == 0 else ""} style="border-bottom:1px solid #ECE7DC;padding:12px 0">'
                     f'<summary style="cursor:pointer;font-weight:700">{md(d)}（週{WD[d.weekday()]}）</summary>'
                     f'<div style="display:flex;flex-direction:column;gap:12px;font-size:14px;padding-top:12px">{render_md(body)}</div></details>')
    warn = (f'<p style="font-size:13px;padding:10px 14px;background:#FBF3E4;border-left:3px solid #8A4B00">AI 整理、<strong>未經人工審閱</strong>。'
            f'每則由 Claude 讀當日自動收集的資料後撰寫，來源等級標示沿用週報規則（一手／二手／僅標題）；引用前請回到原始來源核對。</p>')
    return bw.section(2, '每日摘要（AI 整理，未經審閱）', warn + '<div style="border-top:1px solid #16202B">' + ''.join(items) + '</div>')


# ---------------------------------------------------------------- 新聞
def news_block(mon, sun):
    seen, by = set(), {}
    files = [f for f in sorted((ROOT / 'inbox').glob('????-??-??.md'), reverse=True)
             if mon - dt.timedelta(days=1) <= dt.date.fromisoformat(f.stem) <= sun]
    for f in files:
        txt = f.read_text(encoding='utf-8')
        sec = txt.split('## 三、媒體標題', 1)
        if len(sec) < 2:
            continue
        topic = None
        for line in sec[1].splitlines():
            if line.startswith('## '):
                break
            if line.startswith('### '):
                topic = line[4:].strip()
                continue
            m = re.match(r'- \[(.+)\]\((https?://[^)]+)\)\s*$', line)
            if m and topic and m.group(1) not in seen:
                seen.add(m.group(1))
                by.setdefault(topic, []).append((m.group(1), m.group(2)))
    if not by:
        return ''
    order = {t: i for i, t in enumerate(bw_topic_order())}
    blocks = []
    for topic in sorted(by, key=lambda t: order.get(t, 99)):
        lis = ''.join(f'<li style="margin:6px 0"><a href="{bw.e(u)}">{bw.e(t)}</a></li>' for t, u in by[topic][:5])
        blocks.append(f'<div style="background:#FFFFFF;padding:20px"><h3 style="font-size:14px;font-weight:700;margin-bottom:6px">{bw.e(topic)}</h3>'
                      f'<ul style="padding-left:1.1em;font-size:13.5px">{lis}</ul></div>')
    grid = ('<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:1px;background:#E2DCCF;border:1px solid #E2DCCF">'
            + ''.join(blocks) + '</div>')
    note = f'<p style="font-size:13px;color:{MUTED}">Google News 搜尋結果，只有標題，未讀內文 {bw.TAG2}。同一標題只列一次，每主題最多 5 則。</p>'
    return bw.section(3, '新聞標題', note + grid)


def bw_topic_order():
    return ['期中選舉與 AI', 'CSP 資本支出', 'Neocloud 與信用', 'AI 信用利差', '美債殖利率', '聯準會', '外資與匯率', '輝達與 AI 供應鏈',
            '半導體關稅', 'CPU', '記憶體', '先進封裝', 'ABF 載板', '銅箔基板', '被動元件', '散熱與液冷', '光通訊']


# ---------------------------------------------------------------- 月營收、行事曆、往期
def revenue_block():
    latest = load(ROOT / 'data' / 'tw-supply-chain' / 'latest.json', {})
    ym = latest.get('ym')
    if not ym or not (ROOT / 'data' / 'tw-supply-chain' / f'{ym}.json').exists():
        return ''
    return bw.section(4, f'台廠月營收（最新一期：{ym[:4]}/{ym[4:]}）', bw.revenue_table(ym).replace('padding-top:28px', 'padding-top:0'))


def calendar_block(today):
    p = ROOT / 'kb' / 'risks' / 'calendar.md'
    if not p.exists():
        return ''
    txt = p.read_text(encoding='utf-8').split('## 未來事件', 1)
    if len(txt) < 2:
        return ''
    rows = []
    for line in txt[1].split('## ', 1)[0].splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if not line.startswith('| 20') or len(cells) < 3:
            continue
        m = re.search(r'\d{4}-\d{2}-\d{2}', cells[0])
        d = dt.date.fromisoformat(m.group(0)) if m else None
        if d and d < today:
            continue
        ym_ = re.search(r'\d{4}-\d{2}', cells[0])
        if not d and ym_ and ym_.group(0) < today.isoformat()[:7]:
            continue  # 只有年月、且已過去（例如「2026-09 下旬」）
        rows.append((d, cells[0], re.sub(r'\[\[.*?\]\]|\[([^\]]*)\]\([^)]*\)', lambda mm: mm.group(1) or '', cells[1]), re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', cells[2])))
    rows.sort(key=lambda r: (r[0] is None, r[0] or dt.date.max))
    if not rows:
        return ''
    lis = ''.join(
        f'<li style="display:grid;grid-template-columns:112px minmax(0,1fr);gap:4px 20px;padding:14px 0;border-bottom:1px solid #ECE7DC">'
        f'<time style="{MONO};font-size:13px;font-weight:500;color:{BLUE};padding-top:2px">{bw.e(c)}</time>'
        f'<div style="display:flex;flex-direction:column"><span style="font-weight:700">{bw.e(t)}</span><span style="color:{MUTED};font-size:14px">{bw.e(i)}</span></div></li>'
        for _, c, t, i in rows[:8])
    note = f'<p style="font-size:13px;color:{MUTED}">取自知識庫的風險行事曆（人工維護，可能過時或漏項）。</p>'
    return bw.section(5, '接下來要看的事', note + f'<ol style="list-style:none;padding:0;border-top:1px solid #16202B">{lis}</ol>')


def archive_block(no):
    files = sorted(SITE.glob('20??-W??.html'), reverse=True)
    lis = []
    for f in files:
        auto = AUTO_MARK in f.read_text(encoding='utf-8')
        tag = bw.TAG2.replace('二手', '自動') if auto else bw.TAG1.replace('一手', '人工')
        lis.append(f'<li style="display:flex;align-items:center;gap:10px"><a href="/{f.stem}">{f.stem}</a>{tag}</li>')
    return (ARCHIVE_MARK + bw.section(no, '往期週報', f'<p style="font-size:13px;color:{MUTED}">「人工」＝逐項查證後撰寫；「自動」＝程式彙整，未經審閱。另有 <a href="/live">每日儀表板</a>。</p>'
                                       f'<ul style="list-style:none;padding:0;display:flex;flex-direction:column;gap:8px;font-size:14px">{"".join(lis)}</ul>'))


def sources_block():
    items = [('https://www.twse.com.tw/zh/', '證交所：加權指數、三大法人'), ('https://fred.stlouisfed.org/', 'FRED：利率、利差、匯率'),
             ('https://openapi.twse.com.tw/', '證交所、櫃買中心開放資料：月營收與財報'), ('https://news.google.com/', 'Google News：新聞標題（二手）'),
             (None, '每日摘要：Claude 依 inbox 與知識庫撰寫（AI，未審閱）')]
    lis = ''.join(f'<li>{bw.link(u, t)}</li>' for u, t in items)
    return bw.section(7, '資料來源', f'<ul style="list-style:none;padding:0;display:flex;flex-direction:column;gap:7px;font-size:13.5px">{lis}</ul>')


# ---------------------------------------------------------------- 組頁
def build_issue(monday, today, ind, flows):
    sun = monday + dt.timedelta(days=6)
    week = label_of(monday)
    out = SITE / f'{week}.html'
    if out.exists() and AUTO_MARK not in out.read_text(encoding='utf-8'):
        print(f'{week}: 人工版，略過')
        return week, None, False
    n = numbers(monday, sun, ind, flows)
    if not n:
        print(f'{week}: 本週尚無交易日資料，略過')
        return week, None, False
    partial = sun >= today
    last, prev = n['last'], n['prev']
    parts = [f'加權指數收 {last[1]:,.2f}']
    if prev:
        parts[0] += f'（本週 {(last[1] / prev[1] - 1) * 100:+.2f}%）'
    if n['fd']:
        parts.append(f'三大法人 {len(n["fd"])} 日合計{"買" if n["tot"] >= 0 else "賣"}超 {abs(n["tot"]):,.0f} 億元')
    lead = '；'.join(parts) + '。' + ('本週尚在進行中，內容每天多次自動更新。' if partial else '本週已結束。') + '本頁由程式自動彙整，未經人工審閱。'
    banner = (f'{AUTO_MARK}<div style="margin-top:48px;padding:14px 18px;background:#FBF3E4;border-left:3px solid #8A4B00;font-size:13.5px;line-height:1.75">'
              f'<strong>自動產生・未經人工審閱。</strong>本頁由程式彙整公開數據、新聞標題與 AI 摘要，可能有錯誤或遺漏，數字以各來源原始頁面為準；'
              f'{"本週進行中，每天更新數次。" if partial else "本週已結束，不再更新。"}最後更新：{dt.datetime.now(TZ):%Y-%m-%d %H:%M}（台北）。'
              f'想看逐項查證的人工版，見下方「往期週報」。</div>')
    body = banner + ''.join((numbers_block(n, partial), digests_block(monday, sun), news_block(monday, sun),
                             revenue_block(), calendar_block(today), archive_block(6), sources_block()))
    iss = dict(desc=f'{week} 自動週報：{lead}', lead=lead, span=f'{md(monday)} – {md(sun)}', asof=last[0].replace('-', ' / '),
               footer_notes=['本期為自動產生，沒有人工審閱；每日摘要為 AI 撰寫。需要逐項查證的內容請看標示「人工」的往期週報。'])
    html = bw.page(week, iss, body)
    out.write_text(html, encoding='utf-8')
    print(f'{week}: 自動版 {len(html):,} bytes（{n["ndays"]} 個交易日，{"進行中" if partial else "完整"}）')
    return week, n['ndays'], True


def refresh_index(cur_week, cur_days, prev_week):
    """index.html 指向最新一期；人工版沒有往期清單，複製時補上。"""
    pick = cur_week if (cur_days or 0) >= 2 and (SITE / f'{cur_week}.html').exists() else prev_week
    src = SITE / f'{pick}.html'
    if not src.exists():
        print('index：找不到來源頁，保持不動')
        return
    text = src.read_text(encoding='utf-8')
    if ARCHIVE_MARK not in text:
        text = text.replace('  </div>\n\n  <footer', archive_block(7) + '\n  </div>\n\n  <footer', 1)
    (SITE / 'index.html').write_text(text, encoding='utf-8')
    print(f'index.html ← {pick}')


def main():
    today = dt.datetime.now(TZ).date()
    if '--today' in sys.argv:
        today = dt.date.fromisoformat(sys.argv[sys.argv.index('--today') + 1])
    ind = load(ROOT / 'data' / 'indicators' / 'latest.json', {})
    flows = load(ROOT / 'data' / 'indicators' / 'flows.json', {})
    mon = today - dt.timedelta(days=today.weekday())
    prev_mon = mon - dt.timedelta(days=7)
    pw, _, _ = build_issue(prev_mon, today, ind, flows)
    cw, cdays, _ = build_issue(mon, today, ind, flows)
    refresh_index(cw, cdays, pw)
    return 0


if __name__ == '__main__':
    sys.exit(main())
