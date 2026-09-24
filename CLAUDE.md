# market-brief：每週市場觀點知識庫

用途：定期產出類似「數位經濟基金／台灣好收益基金投資策略」的市場觀點，對象是客戶溝通。
核心資產是 `kb/` 的主題知識庫；`weekly/` 記錄每週變化；`briefs/` 是對客戶的一頁式網頁。

## 目錄

```
kb/macro/        總經（fed.md）
kb/companies/    個股（nvda.md …）
kb/themes/       產業與技術主題（csp-capex、ai-chip-demand、ai-financing、liquid-cooling、adv-packaging、optical、agentic-ai）
kb/risks/        風險事件行事曆（calendar.md）
kb/views.md      目前核心觀點與操作策略（一頁總綱，每週更新）
weekly/          YYYY-Www.md，本週什麼改變了
briefs/          YYYY-Www.html，對客戶的一頁式摘要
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

## 規則

- **來源**：每條證據都要標來源。找不到來源就標「來源待補」，不可編造 URL。
- **種子資料**：標「種子」的內容來自顧克勤簡報（2026/9/23，內含元大／台新／群益投顧資料），
  尚未用公開資料驗證。用在客戶材料前要先查證或改成公開來源。
- **觀點 vs 事實**：事實寫進「關鍵數據」與「證據日誌」；判斷才寫進「目前觀點」。
- **不寫買賣建議與目標價**。對客戶的內容一律先給使用者審閱，不自動發送。
- **顏色**：網頁與圖表漲紅跌綠（台灣慣例）。
- **部署**：如果 briefs 要部署 Vercel，要手動 `vercel --prod`，先取得使用者確認。

## 每週流程

用 `weekly-market-brief` skill（`~/.claude/skills/weekly-market-brief/`），說「做本週市場週報」即可。
