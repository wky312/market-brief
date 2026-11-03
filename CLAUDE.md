# market-brief：每週市場觀點知識庫

用途：定期產出類似「數位經濟基金／台灣好收益基金投資策略」的市場觀點，對象是客戶溝通。
核心資產是 `kb/` 的主題知識庫；`weekly/` 記錄每週變化；`site/` 是對客戶的一頁式網站。

## 目錄

```
kb/macro/        總經（fed.md）
kb/companies/    個股（nvda.md …）
kb/themes/       產業與技術主題（csp-capex、ai-chip-demand、ai-financing、cpu、memory、adv-packaging、abf-substrate、ccl、optical、passive-components、liquid-cooling、agentic-ai）
kb/risks/        風險事件行事曆（calendar.md）
kb/views.md      目前核心觀點與操作策略（一頁總綱，每週更新）
weekly/          YYYY-Www.md，本週什麼改變了
scripts/         可重複執行的資料腳本（fetch_tw_supply_chain.py：台廠月營收與財報，證交所／櫃買中心開放資料）
data/            腳本輸出（data/tw-supply-chain/YYYYMM.json、latest.json）
inbox/           每日自動收集（YYYY-MM-DD.md）：官方公告、台股行情、媒體標題。未經查證，週報時才篩選
.github/workflows/daily-collect.yml  每天台北 17:30 自動執行 daily_collect.py 與 fetch_tw_supply_chain.py，有變動才由機器人提交
scripts/fetch_indicators.py、build_live.py  指標抓取（FRED／證交所／SEC／Yahoo／Polymarket）與儀表板頁面產生器
data/indicators/、data/news/  指標與結構化新聞（給 live.html 用）
site/live.html   AI 資本循環儀表板：**機器每日多次自動產生並自動部署，不經人工審閱**
site/            對客戶的網站（Vercel 專案 weeklyrpt-wky）；YYYY-Www.html 每期一檔，index.html 是最新一期
```

## 主題檔固定格式（新增或修改都要遵守）

```
# 主題名
> 最後更新：YYYY-MM-DD

## 目前觀點
3–5 行。隨時保持最新，只寫「現在的判斷」，不寫過程。

## 關鍵數據
| 項目 | 數值 | 日期 | 來源 |
每個數字都要有日期與來源，來源盡量附 URL。

## 證據日誌（新的加在最上面）
- YYYY-MM-DD｜事件｜來源｜影響：強化／削弱／中性

## 待觀察事項
- 具體可驗證的事，最好有日期或指標
```

## 來源等級標記（每條證據都要標）

- 【一手】：直接讀過原文（公司財報／法說逐字稿／新聞稿、Fed 文件、TWSE 公告）。
- 研究機構（如 TrendForce）的新聞稿讀過原文者標【一手】，並註明「機構預估」；它們引述他人的資料則視同二手。
- 【二手】：可信的新聞或研究，但只讀到摘要、標題或搜尋結果，或是聚合網站。對客戶引用前建議改找原始出處。
- 【種子】：來自顧克勤簡報，尚未查證。
- 遇到 403 或付費牆，不要假裝讀過，標【二手】並註明「搜尋摘要」。

## 規則

- **來源**：每條證據都要標來源。找不到來源就標「來源待補」，不可編造 URL。
- **種子資料**：標「種子」的內容來自顧克勤簡報（2026/9/23，內含元大／台新／群益投顧資料），
  尚未用公開資料驗證。用在客戶材料前要先查證或改成公開來源。
- **觀點 vs 事實**：事實寫進「關鍵數據」與「證據日誌」；判斷才寫進「目前觀點」。
- **不寫買賣建議與目標價**。對客戶的內容一律先給使用者審閱，不自動發送。
- **顏色**：網頁與圖表漲紅跌綠（台灣慣例）。
- **部署**：網站是 https://weeklyrpt-wky.vercel.app 。在 Vercel 與 GitHub 連結完成前，git push 不會觸發部署，要在 repo 根目錄手動 `vercel deploy --prod --yes`（Root Directory 已設為 site），部署前先取得使用者確認。頁面設了 noindex，不會被搜尋引擎收錄。

## 每日摘要（Claude Code 雲端排程 routine，吃訂閱額度非 API 計費）

`market-brief-daily-digest`（https://claude.ai/code/routines/trig_01Hf2zdLjJu8X87fGA5HF13E）每天台北 06:00 執行：
讀當天 `inbox/`，對照 `kb/views.md`／`kb/risks/calendar.md` 的待觀察事項，挑重點寫成 `digests/YYYY-MM-DD.md` 並直接 commit。
只寫這一個檔案，不碰 `kb/`／`site/`，不觸發部署；是給使用者參考的內部筆記，不是正式週報。
跟下面「每日自動收集」是兩個機制：收集用 GitHub Actions（免費、只搬資料）、摘要用 Claude Code routine（吃訂閱額度、需要判斷）。

## 每日自動收集（不需要人做任何事）

GitHub Actions 每天 17:30（台北）執行，把當天的官方公告、台股行情、新聞標題寫進 `inbox/`，並更新台廠月營收與財報。
只收集、不判斷、不部署。機器人會直接提交到 master，所以**開始工作前先 `git pull`**。
SEC 區塊預設關閉（SEC 要求附聯絡 email）；要開啟請在 GitHub repo 設定 secret `SEC_CONTACT`。

## 儀表板 /live（全自動，使用者已同意免審閱上線）

`daily-collect.yml` 每天約 4 次（台北 08:30／14:30／17:30／21:30，GitHub 排程會延遲）及 `digests/**` 有 push 時：收集 → `fetch_indicators.py` → `build_live.py` → 提交 → 用 `VERCEL_TOKEN` 直接 `vercel deploy --prod`。
需要 GitHub secrets：`SEC_CONTACT`（已設）、`VERCEL_TOKEN`（沒設就只收集不部署）。每日摘要會原樣上網並標「AI 整理、未經人工審閱」。
**自動週報（2026-11-03 起，使用者同意免審閱、可以有錯、標示清楚即可）**：同一個 workflow 的「自動週報」步驟跑 `scripts/build_weekly_auto.py`，每次產生上週與本週兩頁 `site/YYYY-Www.html`（數字＋AI 每日摘要＋新聞標題＋月營收＋行事曆，頁面有 `<!-- auto-weekly -->` 標記與「自動產生・未經人工審閱」橫幅），並讓 `site/index.html` 指向最新一期（本週有 2 個以上交易日用本週，否則用上週）。
**人工週報**（`scripts/weekly_specs.py` + `build_weekly.py`，逐項查證）沒有 auto 標記，自動流程不會覆蓋；使用者要的話再說「做本週市場週報」。人工版與自動版並存，往期清單會標「人工」「自動」。CI 部署會把 repo 內當下的 `site/` 全部上線。
燈號門檻在 `fetch_indicators.py` 的 `lights()`。簡報來源（復華 00418A 內部資料）不得在公開頁面引用或標示。

## 每週流程

用 `weekly-market-brief` skill（`~/.claude/skills/weekly-market-brief/`），說「做本週市場週報」即可。
