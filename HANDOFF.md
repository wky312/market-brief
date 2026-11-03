# HANDOFF — market-brief（換電腦或換 session 時先讀這份）

> 最後更新：2026-10-04。這份文件要能讓完全沒有前情的新 session 直接接手。

## 這是什麼

每週 AI 供應鏈市場觀點週報，給客戶溝通用。三個部分：

| 部分 | 位置 | 說明 |
|---|---|---|
| 知識庫 | `kb/` | 依主題拆的 Markdown（總經、個股、12 個產業主題、風險行事曆、總綱 `views.md`），每檔固定格式，每條證據標來源等級 |
| 網站 | `site/` | 靜態 HTML，部署在 **https://weeklyrpt-wky.vercel.app**（Vercel 專案 `weeklyrpt-wky`）。每期一檔 `site/YYYY-Www.html`，`index.html` 是最新一期 |
| 每日自動收集 | `.github/workflows/daily-collect.yml` | 每天台北 17:30 跑，寫 `inbox/YYYY-MM-DD.md` 與 `data/`，機器人直接提交到 master |

格式規範、來源等級標記、規則都在 `CLAUDE.md`，**先讀它**。

## 在新電腦接手（依序）

1. 裝好：Claude Code、git、Python 3.12+、Node.js。
2. `npm i -g vercel`、`gh auth login`、`vercel login`（帳號 wky312，team「wky312's projects」）。
3. `git clone https://github.com/wky312/market-brief.git`（私有 repo，需 GitHub 授權），進資料夾後：
   `pip install -r scripts/requirements.txt`
4. **在 repo 根目錄**執行 `vercel link --yes --project weeklyrpt-wky`（`.vercel/` 被 gitignore，每台電腦要自己連一次）。
   ⚠️ 不要在 `site/` 裡執行 link：專案的 Root Directory 已設為 `site`，從 `site/` 部署會找不到路徑。
5. 週報 skill：`weekly-market-brief` 是全域 skill。用 claude-kit 的 `install.sh` 還原；沒有的話複製 `docs/skill-backup/weekly-market-brief/SKILL.md` 到 `~/.claude/skills/weekly-market-brief/SKILL.md`。
6. **每次開工前先 `git pull`**：機器人每天都會提交新檔案。
7. 在這個資料夾開 Claude Code，說「做本週市場週報」。

專案記憶（memory）只存在原本那台電腦，不會自動跟過來；需要的資訊都已寫在這份文件與 `CLAUDE.md`。

## 每週流程

`git pull` → 「做本週市場週報」→ 我讀最近 7 天 `inbox/` 挑線索並回頭查證原文 → 更新 `kb/` → 複製上一期 `site/*.html` 換內容 → **`vercel deploy --yes` 產生預覽網址給使用者看** → 使用者說 OK 才 `vercel deploy --prod --yes`。

**使用者的鐵則**：部署前一定先讓使用者看過、同意才上線；預覽網址有 Vercel 登入保護，用使用者自己的帳號看。

## 目前狀態（2026-10-04）

- 網站已上線，內容是 **2026-W40 補完版（資料截至 10/04）**。第一版 9/30 出刊、資料截至 9/30，本版補上 10/01–10/04：
  - **美光 FQ4（一手，SEC 8-K 附件 99.1）**：營收 542.3 億美元、non-GAAP 毛利率 87.0%、EPS 33.42 美元，全面優於指引與共識；FQ1 FY2027 指引 615 億 ±15 億。FQ3 數字也由 StockTitan 轉載**升級為 SEC 原文**。
  - **Fed 主席（一手）**：Kevin Warsh 2026-05-22 就任；**「未提交點陣圖」也成立** —— 9/16 SEP 註腳僅 18 人提交（FOMC 滿額 19），Warsh 記者會親口說「those aren't my forecasts. Those are the forecasts of my 18 colleagues」（逐字稿 p.13）。
    ⚠️ 當日稍早曾誤判成「被推翻」（理由是「點陣圖存在」）—— 那是把「有沒有點陣圖」與「主席有沒有提交自己那一點」混為一談，經使用者指正後更正。
  - 台積電 Q3 法說會 10/15（一手，證交所公告）入風險行事曆。
  - 台股：W40 僅 4 個交易日（9/25 中秋、9/28 教師節休市），10/2 收 48,475.74 創收盤新高、全週 +0.94%。
  - 版面：「本週三件事」改「四件事」，grid minmax 220→300px 排成 2×2（原本 3+1 會留空白格）。400px／1100px 實測零溢出。
- 網站原有結構不變：11 張主題卡、台廠月營收表、風險行事曆、資料來源。
- 知識庫已建：CPU、記憶體、ABF 載板、銅箔基板、被動元件、散熱與液冷、先進封裝、光通訊、AI 融資、CSP 資本支出、Fed、輝達等。
- 台廠 13 家的 8 月月營收與上半年財報已用官方開放資料補上（`data/tw-supply-chain/202608.json`）。
- 每日自動收集已在 GitHub 上實測成功（零來源失敗）。
- **每日摘要**（2026-09-30 上線）：Claude Code 雲端 routine `market-brief-daily-digest`，每天台北 06:00 讀 inbox 寫 `digests/YYYY-MM-DD.md`，吃使用者訂閱額度非 API 計費。管理：https://claude.ai/code/routines/trig_01Hf2zdLjJu8X87fGA5HF13E

## 儀表板 /live（2026-10-29 新增）

`site/live.html` 由 `scripts/build_live.py` 產生，資料來自 `data/indicators/latest.json`、`data/news/latest.json`、最新 `digests/*.md`。
自動部署走 GitHub Actions + Vercel token（不依賴 Vercel↔GitHub App）。細節見 `CLAUDE.md`。
- Polymarket 在本機被 SSL 擋（公司網路攔截），只能在 Actions 上驗證；抓不到時該卡片自動省略。
- SEC XBRL 是年度累計，`quarterly()` 用相減還原單季；各公司標籤不同，`pick()` 挑最新季最晚的標籤。利息保障倍數僅供試算。
- 「AI 高收益債利差」無免費來源，用 FRED 全體高收益 OAS 代理（約 318bp，與券商 AI 專屬指數口徑不同）。
- 週報 W41–W43 已於 2026-10-29 補寫（`scripts/build_weekly.py` + `scripts/weekly_specs.py`，沿用 W40 版型；內容寫在 specs，不是手改 HTML）。在分支 `weekly/w41-w43`，**使用者看過預覽同意後才合併 master**（合併後 CI 會把整個 `site/` 部署上線）。W44 起請接著這套做法。

- ⚠️ `data/tw-supply-chain/202608.json` 的上櫃公司（台燿、信昌電、雙鴻）數值與 9 月檔相同，疑似月份輪替時被覆蓋，8 月檔不可信（9 月檔月增率與 W40 的 8 月數字吻合）。待查 `fetch_tw_supply_chain.py`。

## 自動週報（2026-11-03 新增）

`scripts/build_weekly_auto.py`（由 daily-collect.yml 呼叫）自動產生 W44 起的週報，見 `CLAUDE.md`。人工週報 W41–W43 在 `weekly_specs.py`。上市／上櫃月營收月份不同步的 bug 已修（每家用自己的資料年月）；`202608.json` 的上櫃數字仍是錯的（已無法重抓）。

## 待辦

**需要使用者動手**
- **Vercel 接 GitHub**：`vercel git connect` 一直失敗，原因是 Vercel 的 GitHub App 沒有這個私有 repo 的存取權。使用者要到 https://github.com/apps/vercel/installations/select_target → 選個人帳號 wky312 → Configure → Repository access → 加入 `market-brief`。完成後在 repo 根目錄執行 `vercel git connect https://github.com/wky312/market-brief --yes`。
  接上後的流程：開分支 push → Vercel 自動產生預覽網址 → 使用者看過 → 合併 master 才自動上正式站。專案已預設「只有 `site/` 有變動才建置」（Ignored Build Step：`git diff --quiet HEAD^ HEAD -- .`），所以每天的資料提交不會觸發部署。
- **SEC 公告（選用）**：每日收集的 SEC 區塊預設關閉，因為 SEC 規定存取時要附聯絡 email。要開就在 GitHub repo 設 secret `SEC_CONTACT`。

**內容待補**
- ~~9/30 美光 FQ4 財報結果~~ ✅ 2026-10-04 完成（一手 SEC 原文）
- ~~美光原始新聞稿（SEC 連線失敗）~~ ✅ 2026-10-04 完成，FQ3／FQ4 都已改讀 SEC 8-K
- ~~Fed 主席與「Warsh 未提交點陣圖」~~ ✅ 2026-10-04 查證：**兩條都成立**（SEP 僅 18 人提交／滿額 19；Warsh 記者會親口說「my 18 colleagues」）
- 習近平訪美結果（9/25 後）→ `kb/risks/us-policy.md`、`kb/risks/calendar.md`
- 仍是「種子」未查證：液冷用量與產值推估（水冷板 2→5 個等）、CoWoS 擴產 40–50%、LightCounting 論點、中際旭創與 1.6T、Agentic AI／工業電腦、A100 租賃至 2029
- **W40 擱置、下週優先查證**（僅讀到媒體標題，未進客戶版）：玻璃基板 TGV 與輝達規劃、韓國 9 月半導體出口 +262.8%（幅度可疑）、SEMCO 調漲 MLCC、AMD Venice 2027 完售、中國 3.2T 光模組出口管制
- CSP 資本支出：逐家核對最新指引，取代目前的二手彙整（簡報 7300+ 億落在公開估計 6500–7700 億內，口徑不同）
- ABF 載板、CCL、被動元件、散熱：補法說會內容（長約、產能、M9 認證）；報價與供需缺口多為二手
- 美光原始新聞稿（SEC 連線失敗，目前是 StockTitan 轉載）；三星、SK 海力士最新財報

## 重要眉角（踩過的雷）

- **損益表是年度累計**：證交所、櫃買中心開放資料的損益表，季別=2 代表 1–6 月，不是單季。網站與 kb 一律標「上半年累計」。月營收單位是千元。聯茂媒體報導的「Q2 毛利率 22.02%」與官方上半年 17.33% 口徑不同，加權後吻合。
- **來源等級**：【一手】直接讀過原文；【二手】媒體或只讀到摘要；【種子】來自顧克勤簡報未查證。TrendForce 新聞稿讀過原文標一手並註明「機構預估」。CNBC 多頁擋爬蟲（403），只能引用搜尋摘要並標二手。
- **簡報與公開資料的出入**（已在 kb 修正）：輝達財報日是 8/26；Fed 已在 9/16 升息一碼至 3.75–4.00%；Xi 訪美是 9/23–25；Anthropic 上市延後到 10 月下旬；輝達融資平台只是 MOU；半導體關稅已由商務部長確認準備中。
- **網站名稱用連字號**：`weeklyrpt-wky`，因為底線不能出現在網址主機名稱。
- **部署**：Vercel 專案 Root Directory 是 `site`；在 repo 根目錄部署。網站設了 noindex（`site/vercel.json` 標頭與頁面 meta）。Vercel 的 SSO 保護是 `all_except_custom_domains`：預覽網址要登入，正式網址是公開的。
- **設計**：版型來自使用者用 Claude Design 做的設計稿（暖米色底、深藍黑刊頭、宋體標題、紅色編號章節）。設計稿 zip 沒有存進 repo，現在 `site/2026-W39.html` 就是模板：新一期複製它只換內容。漲紅跌綠。
- **每日收集的網路問題**：本機偶爾被櫃買中心大檔案重置連線，失敗會記在 inbox 檔尾，不影響其他來源；GitHub 雲端環境實測正常。
- **不要在 Windows 用 `vercel api`** 時讓 Git Bash 改寫路徑，需先 `export MSYS_NO_PATHCONV=1`。
- 使用者的 email 不要送給第三方服務（例如 SEC），除非使用者明確同意。
