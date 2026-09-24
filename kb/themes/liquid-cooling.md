# 散熱與液冷
> 最後更新：2026-09-24（W39：滲透率與供應商經 TrendForce 查證；用量與產值推估仍為種子）

## 目前觀點
- 液冷從選配變標配：TrendForce 預估 AI 晶片液冷滲透率 2025 年約 33%、2026 年 53%、2027 年接近 60%；單顆晶片功耗已超過 1 kW，機櫃級方案達數百千瓦。
- Google 是最積極的採用者，超過 80% 的 AI 伺服器已用液冷；輝達 GB／VR 機櫃 2026 年出貨預期翻倍。
- 液冷範圍擴大：從 GPU、CPU 延伸到 CX9 網卡、配電板（busbar）、光收發模組，單機櫃散熱價值提高。
- 供應商：水冷板主要廠商含 Cooler Master、奇鋐（AVC）、BOYD、雙鴻（Auras）；健策（Jentech）為 Rubin 平台均熱片獨家供應。奇鋐預計 3Q 開始出貨 Vera Rubin 水冷板模組（工商時報，二手）。
- Vera Rubin 預計 Q3 占輝達資料中心營收約 20%（輝達法說，一手），與放量時程一致。

## 關鍵數據
| 項目 | 數值 | 日期 | 來源 |
|---|---|---|---|
| AI 晶片液冷滲透率 | 2025：約 33%；2026：53%；2027：接近 60% | 2026-08-17 | 【一手，機構預估】[TrendForce](https://www.trendforce.com/presscenter/news/20260817-13183.html) |
| Google 液冷占其 AI 伺服器 | 逾 80% | 2026-08-17 | 【一手，機構預估】同上 |
| 輝達 GB／VR 機櫃 2026 出貨 | 預期翻倍；GPU 機櫃需求年增逾 30% | 2026-08-17 | 【一手，機構預估】同上 |
| Vera Rubin 占輝達資料中心營收 | 約 20%（Q3） | 2026-08-26 | 【一手】[輝達法說](https://investor.nvidia.com/files/content_files/TRANSCRIPT_-NVIDIA-Corp-NVDA-US-Q2-2027-Earnings-Call-26-August-2026-5_00-PM-ET.pdf) |
| Rubin 水冷板模組用量 | 2 個 → 5 個 | 3Q26 放量 | 【種子】簡報，未查證 |
| Rubin 每層 Compute Tray 產值 | 成長 >50%（推估） | — | 【種子】簡報 |
| ASIC 水冷總產值 vs VR200 | 至少持平，或高 30–50%（推估） | — | 【種子】簡報 |

## 證據日誌（新的在最上面）
- 2026-09-24｜彙整 TrendForce 滲透率、供應商與 Rubin 時程｜見上表｜影響：強化
- 2026-08-19｜奇鋐預計 3Q 出貨 Vera Rubin 水冷板模組，已進 AWS、Google、Meta、OpenAI 等 ASIC 平台供應鏈；健策獨家供應 Rubin 均熱片｜【二手】[工商時報](https://www.ctee.com.tw/news/20260819700751-430503)（已讀）｜影響：強化
- 2026-08-17｜TrendForce：液冷成為高階 AI 基礎設施標配｜【一手，機構預估】[TrendForce](https://www.trendforce.com/presscenter/news/20260817-13183.html)｜影響：強化
- 2026-09-23｜簡報整理 Rubin 與 ASIC 水冷用量與產值推估｜【種子】簡報第 8 頁｜影響：強化（未查證）

## 待觀察事項
- **台廠一手數據**：奇鋐、雙鴻、健策的月營收與法說（搜尋結果曾提到「川湖營收暴增 344%」「3 檔卡缺料、1 檔遭砍 EPS」，文章 403 讀不到，未查證）
- Rubin 水冷板模組實際出貨與客戶認證；「2 個 → 5 個」用量說法找原始來源
- Rubin Ultra 規格是否改變冷卻設計
