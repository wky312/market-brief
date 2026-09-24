---
name: weekly-market-brief
description: Use when the user wants the weekly market brief or to update the market knowledge base — 做本週市場週報, 更新知識庫, 市場觀點週報, 客戶溝通用一頁式摘要, or asks a client-facing question about AI supply chain/Fed/risk themes that the market-brief kb can answer.
---

# 每週市場觀點週報

專案位置：market-brief repo 根目錄（`git clone https://github.com/wky312/market-brief.git`；原本在 `C:\Users\WKY\CLAUDE\market-brief\`）。先讀該資料夾的 `HANDOFF.md` 與 `CLAUDE.md`，主題檔格式與規則以它為準。

## 兩種用法

1. **產出週報**（下面的流程）：蒐集 → 更新 kb → 產出網頁 → 使用者審閱。
2. **回答客戶問題**：直接讀 `kb/` 相關主題檔回答，附上來源與日期。標「種子」或「來源待補」的資料要明講尚未查證。不寫買賣建議與目標價。

## 週報流程

先算出本週的 ISO 週次（例如 `2026-W39`），下面的檔名都用它。

### 1. 蒐集
- **先 `git pull`**：GitHub Actions 每天會提交 `inbox/YYYY-MM-DD.md`（官方公告、台股行情、媒體標題，未經查證）與 `data/`。讀最近 7 天的 inbox，挑出值得追的項目，回頭找原文查證；inbox 裡的媒體標題只是線索，不能直接當證據。
- 讀 `kb/views.md` 與各主題檔的「待觀察事項」與 `kb/risks/calendar.md`，那就是本週的搜尋清單。
- 用 WebSearch／WebFetch 搜本週新聞、財報、法說、官方公告，優先官方與一手來源（公司 IR、Fed、TWSE 公告、LightCounting 等公開摘要），其次是主流財經媒體。
- 市場數據（加權指數、個股、美股）用 `tw-market-data` skill。
- 台廠月營收與財報：在 market-brief 資料夾執行 `python scripts/fetch_tw_supply_chain.py`（證交所、櫃買中心開放資料，一手；月營收約每月 10 日前公布，財報依季）。注意損益表是**年度累計**，季別=2 代表 1–6 月，不是單季。追蹤名單在腳本的 WATCHLIST。
- 不要編造數字或 URL。找不到來源就標「來源待補」。

### 2. 更新知識庫
- 把新證據加到各主題檔「證據日誌」**最上面**：`日期｜事件｜來源 URL｜影響：強化／削弱／中性`。
- 「關鍵數據」有新數字就更新（附日期與來源）。
- 只有判斷真的改變時才動「目前觀點」，並更新檔頭的「最後更新」日期。
- 種子資料若被公開來源證實，把「（種子）」改成實際來源 URL。
- 有新主題（例如新的產業趨勢）就照固定格式新增檔案，並在 `kb/views.md` 的主題連結補上。

### 3. 風險行事曆
- `kb/risks/calendar.md`：加入未來事件，已發生的搬到「已發生」並寫結果，保持由近到遠。

### 4. 週紀錄
- 寫 `weekly/YYYY-Www.md`：本週什麼改變了、本週新增證據、下週待辦。這是給使用者審閱的重點。

### 5. 產出一頁式網頁
- 網站在 `site/`（Vercel 專案 `weeklyrpt-wky`，https://weeklyrpt-wky.vercel.app）。每期一個檔案 `site/YYYY-Www.html`，最新一期同時複製成 `site/index.html`。
- **版型沿用上一期 `site/YYYY-Www.html`**：複製後只換內容，不要重新設計。結構固定為刊頭（期號、涵蓋期間、資料截至、來源標示）→ 01 本週三件事 → 02 本週關鍵數字 → 03 觀點有什麼變化 → 04 主題速覽 → 05 接下來要看的事 → 06 資料來源 → 免責聲明。
- 設計語彙（來自使用者提供的設計稿）：暖米色底 `#F3F0E9`、白色版心（最寬 880px）、深藍黑刊頭 `#16202B`、Noto Serif TC 標題、IBM Plex Mono 標籤與數字、紅色 `#B3261E` 章節編號、藍色 `#1F3A5F` 強調。漲紅跌綠。
- 一手來源用實心藍底標籤、二手用空心標籤；每個數字與觀點旁都要標。
- 只放已查證（一手／二手）的內容；仍是【種子】的項目不放進客戶版。
- 不放買賣建議、目標價；語氣是「我們觀察到什麼、為什麼重要、接下來看什麼」。
- 靜態純 HTML，不依賴任何 runtime。本機用 `file://` 開或截圖檢查桌機與手機（400px）寬度，數字表格在手機上要能看到四欄。

### 6. 審閱後才發布
- 先在對話裡列出：本週觀點變化、標「來源待補」的項目、檔案路徑。
- 部署要從 **repo 根目錄**執行（專案 Root Directory 已設為 `site`，`.vercel` 連結在根目錄）：先 `vercel deploy --yes` 產生預覽網址給使用者看（預覽有 Vercel 登入保護），使用者確認後才 `vercel deploy --prod --yes`。Git 連結成功後改成：開分支 push → 看預覽 → 合併到 master 即自動上正式站。部署後用 curl 驗證首頁與 `/YYYY-Www`。
- 對客戶的材料一律經使用者把關，不自動發送。

## 收尾
- 在 `market-brief` 資料夾用 git commit（訊息如 `week 2026-W39: 更新 kb 與週報`），是否 push 依使用者要求。
