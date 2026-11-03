"""產生週報網頁 site/YYYY-Www.html：沿用上一期（預設 2026-W40）的刊頭、樣式與頁尾，只換內容。

內容寫在 scripts/weekly_specs.py 的 ISSUES；每期欄位見該檔開頭。
用法：python scripts/build_weekly.py 2026-W41 [2026-W42 ...]
最新一期要自己另存成 site/index.html（並確認使用者同意再部署）。
"""
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from weekly_specs import ISSUES  # noqa: E402

TEMPLATE = ROOT / 'site' / '2026-W40.html'
RED, BLUE, GREEN, MUTED = '#B3261E', '#1F3A5F', '#1E7A46', '#5E6670'
MONO = "font-family:'IBM Plex Mono',monospace"
SERIF = "font-family:'Noto Serif TC',serif"
NUM = f"{MONO};font-variant-numeric:tabular-nums;white-space:nowrap"
TAG1 = (f'<span style="{MONO};font-size:11px;line-height:1.4;white-space:nowrap;flex-shrink:0;padding:2px 7px;border-radius:3px;'
        f'background:{BLUE};color:#FFFFFF;white-space:nowrap">一手</span>')
TAG2 = (f'<span style="{MONO};font-size:11px;line-height:1.4;white-space:nowrap;flex-shrink:0;padding:1px 6px;border-radius:3px;'
        f'border:1px solid #C9C1B2;color:{MUTED}">二手</span>')
KIND = {'已證實': (BLUE, '#E4ECF4'), '留意': ('#8A4B00', '#FBEBD2'), '查證後排除': (MUTED, '#ECE7DC')}


def e(x):
    return html.escape(str(x), quote=True)


def up(t):
    return f'<span style="color:{RED}">{t}</span>'


def dn(t):
    return f'<span style="color:{GREEN}">{t}</span>'


def tag(src):
    return TAG1 if src == '一手' else TAG2


def link(url, text):
    return f'<a href="{e(url)}">{e(text)}</a>' if url else e(text)


def head(no, title, extra=''):
    return (f'<div style="display:flex;align-items:baseline;gap:14px"><span style="{MONO};font-size:12px;color:{RED};letter-spacing:0.08em">{no:02d}</span>'
            f'<h2 style="{SERIF};font-size:24px;font-weight:700;letter-spacing:0.02em">{e(title)}</h2>{extra}</div>')


def section(no, title, inner):
    return f'    <section style="padding-top:56px;display:flex;flex-direction:column;gap:18px">\n      {head(no, title)}\n{inner}\n    </section>\n\n'


def sec_three(iss):
    cards = []
    for kind, color, title, body, src in iss['three']:
        c = RED if color == 'red' else BLUE
        cards.append(
            f'<div style="background:#FFFFFF;padding:24px 22px;display:flex;flex-direction:column;gap:12px">'
            f'<span style="{MONO};font-size:11.5px;letter-spacing:0.12em;color:{c};border-bottom:2px solid {c};align-self:flex-start;padding-bottom:4px">{e(kind)}</span>'
            f'<h3 style="font-size:16.5px;font-weight:700;line-height:1.55;text-wrap:pretty">{e(title)}</h3>'
            f'<p style="font-size:14px;color:{MUTED};text-wrap:pretty">{body} {tag(src)}</p></div>')
    n = len(cards)
    grid = ('<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:1px;background:#E2DCCF;border:1px solid #E2DCCF">'
            + ''.join(cards) + '</div>')
    return section(1, f'本週{"三四五六"[n - 3]}件事', grid)


def sec_numbers(iss):
    th = lambda t, a, p: f'<th style="text-align:{a};padding:{p};font-size:11.5px;font-weight:500;color:{MUTED};letter-spacing:0.08em">{t}</th>'  # noqa: E731
    rows = []
    for label, val, delta, date, src in iss['numbers']:
        d = f' <span style="font-size:13px">{delta}</span>' if delta else ''
        rows.append(
            f'<tr style="border-bottom:1px solid #ECE7DC"><td style="padding:13px 12px 13px 0">{label}</td>'
            f'<td style="padding:13px 12px;text-align:right;{NUM}"><span style="font-weight:500">{val}</span>{d}</td>'
            f'<td style="padding:13px 12px;text-align:right;{MONO};color:{MUTED};font-size:13px">{e(date)}</td>'
            f'<td style="padding:13px 0 13px 12px;text-align:right">{tag(src)}</td></tr>')
    tbl = (f'<div style="overflow-x:auto;border-top:2px solid #16202B;border-bottom:1px solid #16202B">'
           f'<table style="border-collapse:collapse;width:100%;min-width:560px;font-size:14px"><thead><tr style="border-bottom:1px solid #16202B">'
           f'{th("項目", "left", "10px 12px 10px 0")}{th("數值", "right", "10px 12px")}{th("日期", "right", "10px 12px")}{th("來源", "right", "10px 0 10px 12px")}'
           f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
           f'<p style="font-size:12.5px;color:{MUTED};line-height:1.7">{iss["numbers_note"]}</p>')
    return section(2, '本週關鍵數字', tbl)


def sec_changes(iss):
    items = []
    for kind, title, body, src in iss['changes']:
        fg, bg = KIND[kind]
        items.append(
            f'<li style="display:grid;grid-template-columns:84px minmax(0,1fr);gap:8px 20px;padding:18px 0;border-bottom:1px solid #ECE7DC">'
            f'<span><span style="display:inline-block;font-size:12px;font-weight:500;line-height:1;padding:6px 9px;border-radius:3px;color:{fg};background:{bg};white-space:nowrap">{kind}</span></span>'
            f'<div style="display:flex;flex-direction:column;gap:4px"><strong style="font-weight:700">{e(title)}</strong>'
            f'<p style="color:#3E4852;font-size:14.5px">{body} {tag(src)}</p></div></li>')
    return section(3, '觀點有什麼變化', f'      <ul style="list-style:none;padding:0;display:flex;flex-direction:column;border-top:1px solid #16202B">{"".join(items)}</ul>')


def revenue_table(ym_label):
    d = json.loads((ROOT / 'data' / 'tw-supply-chain' / f'{ym_label}.json').read_text(encoding='utf-8'))['companies']
    th = lambda t, a, p: f'<th style="text-align:{a};padding:{p};font-size:11.5px;font-weight:500;color:{MUTED};letter-spacing:0.08em">{t}</th>'  # noqa: E731
    m = int(ym_label[4:])
    months = next((c['income_ytd']['months_covered'] for c in d.values() if c.get('income_ytd')), 6)
    gm_label = {3: '第一季', 6: '上半年', 9: '前三季', 12: '全年'}.get(months, f'1–{months} 月')
    rows, last = [], None
    for code, c in d.items():
        if 'revenue' not in c:
            continue
        r, inc = c['revenue'], c.get('income_ytd') or {}
        theme = c['theme'] if c['theme'] != last else ''
        border = 'border-top:1px solid #D9D2C3;' if theme and last else ''
        last = c['theme']
        pct = lambda v: (up if v >= 0 else dn)(f'{v:+.1f}%')  # noqa: E731
        odd = f' <span style="{MONO};font-size:11px;color:#8A4B00">{int(r["ym"][4:])} 月</span>' if r.get('ym') and r['ym'] != ym_label else ''  # 上市上櫃公布月份不同步時標出
        gm = f'{inc["gross_margin_pct"]:.1f}%' if inc.get('gross_margin_pct') is not None else '—'
        rows.append(
            f'<tr style="border-bottom:1px solid #ECE7DC;{border}"><td style="padding:11px 12px 11px 0"><span style="font-weight:500">{e(c["name"])}</span> '
            f'<span style="{NUM};font-size:12px;color:{MUTED}">{code}</span></td><td style="padding:11px 12px;font-size:13px;color:{MUTED}">{e(theme)}</td>'
            f'<td style="padding:11px 12px;text-align:right;{NUM}">{r["month_bn"]:.1f}{odd}</td>'
            f'<td style="padding:11px 12px;text-align:right;{NUM}">{pct(r["yoy_pct"])}</td>'
            f'<td style="padding:11px 12px;text-align:right;{NUM}">{pct(r["ytd_yoy_pct"])}</td>'
            f'<td style="padding:11px 0 11px 12px;text-align:right;{NUM}">{gm}</td></tr>')
    return (f'<div style="display:flex;flex-direction:column;gap:14px;padding-top:28px">'
            f'<h3 style="{SERIF};font-size:20px;font-weight:700;letter-spacing:0.02em">台灣供應鏈月營收與毛利率</h3>'
            f'<div style="overflow-x:auto;border-top:2px solid #16202B;border-bottom:1px solid #16202B"><table class="tw" style="border-collapse:collapse;width:100%;min-width:620px;font-size:14px">'
            f'<thead><tr style="border-bottom:1px solid #16202B">{th("公司", "left", "10px 12px 10px 0")}{th("主題", "left", "10px 12px")}{th(f"{m} 月營收（億元）", "right", "10px 12px")}'
            f'{th("年增", "right", "10px 12px")}{th(f"1–{m} 月累計年增", "right", "10px 12px")}{th(gm_label + "毛利率", "right", "10px 0 10px 12px")}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
            f'<p style="font-size:12.5px;color:{MUTED};line-height:1.7">資料：證交所、櫃買中心開放資料 {TAG1}。月營收單位為新台幣億元；毛利率為「{gm_label}累計」（損益表是年度累計，季別=2 即 1–6 月、季別=3 即 1–9 月），'
            f'新一季財報公布前，不能與月營收年增直接比較。標示橘色月份的列，是該公司（多為上櫃）尚未更新到本月。</p></div>')


def sec_themes(iss):
    cards = []
    for t in iss['themes']:
        title, lead, bullets, src = t['title'], t['lead'], t['bullets'], t['src']
        wide = ';grid-column:1 / -1' if t.get('wide') else ''
        lis = ''.join(f'<li>{b}</li>' for b in bullets)
        cards.append(
            f'<div style="background:#FAF8F3;border:1px solid #E2DCCF;padding:22px 22px 20px;display:flex;flex-direction:column;gap:12px{wide}">'
            f'<h3 style="{SERIF};font-size:18px;font-weight:700">{e(title)}</h3>'
            f'<p style="font-size:14.5px;font-weight:500;color:{BLUE};line-height:1.65;text-wrap:pretty">{lead}</p>'
            f'<ul style="padding-left:1.1em;display:flex;flex-direction:column;gap:6px;font-size:14px;color:#3E4852">{lis}</ul>'
            f'<p style="font-size:12.5px;color:{MUTED};margin-top:auto;padding-top:10px;border-top:1px solid #E2DCCF">{src}</p></div>')
    inner = (f'      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px">{"".join(cards)}</div>\n'
             + (iss.get('revenue_table') and revenue_table(iss['revenue_table']) or ''))
    return section(4, '主題速覽', inner)


def sec_upcoming(iss):
    lis = []
    for date, color, title, body in iss['upcoming']:
        c = {'red': RED, 'blue': BLUE, 'grey': MUTED}[color]
        lis.append(
            f'<li style="display:grid;grid-template-columns:112px minmax(0,1fr);gap:4px 20px;padding:14px 0;border-bottom:1px solid #ECE7DC">'
            f'<time style="{MONO};font-size:13px;font-weight:500;color:{c};padding-top:2px">{e(date)}</time>'
            f'<div style="display:flex;flex-direction:column"><span style="font-weight:700">{e(title)}</span><span style="color:{MUTED};font-size:14px">{body}</span></div></li>')
    return section(5, '接下來要看的事', f'      <ol style="list-style:none;padding:0;display:flex;flex-direction:column;border-top:1px solid #16202B">{"".join(lis)}</ol>')


def sec_sources(iss):
    def col(label, tg, items):
        lis = ''.join(f'<li>{link(u, t)}</li>' for u, t in items)
        return (f'<div style="display:flex;flex-direction:column;gap:10px"><h3 style="font-size:14px;font-weight:700;display:flex;align-items:center;gap:8px">{tg}{label}</h3>'
                f'<ul style="list-style:none;padding:0;display:flex;flex-direction:column;gap:7px;font-size:13.5px;line-height:1.6">{lis}</ul></div>')
    inner = ('      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:28px;border-top:1px solid #16202B;padding-top:18px">'
             + col('直接讀過原文', TAG1.replace('padding:2px 7px', 'padding:1px 6px'), iss['sources1'])
             + col('媒體報導，部分僅讀到摘要', TAG2, iss['sources2']) + '</div>')
    return section(6, '資料來源', inner)


def page(week, iss, body):
    """沿用 W40 的刊頭與頁尾，組成完整 HTML。iss 需有 desc、lead、span、asof、footer_notes。"""
    t = TEMPLATE.read_text(encoding='utf-8')
    pre, rest = t.split('  <div style="padding:8px clamp(24px,6vw,64px) 56px;', 1)
    foot = rest[rest.index('  <footer'):]
    sub = lambda pat, rep, s: re.sub(pat, lambda _m: rep, s, count=1, flags=re.S)  # noqa: E731
    pre = pre.replace('2026-W40', week)
    pre = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + e(iss['desc']), pre, count=1)
    pre = sub(r'(<p style="font-size:17px[^>]*>).*?(</p>)', iss['lead'].join(['<p style="font-size:17px;line-height:1.85;color:#D6DCE3;max-width:36em;text-wrap:pretty">', '</p>']), pre)
    pre = pre.replace('9/28 – 10/4', iss['span']).replace('2026 / 10 / 4', iss['asof'])
    notes = ''.join(f'    <p>{n}</p>\n' for n in iss['footer_notes'])
    foot = re.sub(r'(<p>本頁為公開資訊整理.*?</p>\n)(.*?)(  </footer>)',
                  lambda m: m.group(1) + '    <p>標示「二手」者，代表引自媒體或彙整網站，尚未逐字對照原始文件。</p>\n' + notes + m.group(3), foot, count=1, flags=re.S)
    return pre + '  <div style="padding:8px clamp(24px,6vw,64px) 56px;display:flex;flex-direction:column">\n\n' + body + '\n  </div>\n\n' + foot


def build(week):
    iss = ISSUES[week]
    body = ''.join((sec_three(iss), sec_numbers(iss), sec_changes(iss), sec_themes(iss), sec_upcoming(iss), sec_sources(iss)))
    out = ROOT / 'site' / f'{week}.html'
    out.write_text(page(week, iss, body), encoding='utf-8')
    print(f'{out.name}: {out.stat().st_size:,} bytes')


if __name__ == '__main__':
    for w in sys.argv[1:] or sorted(ISSUES):
        build(w)
