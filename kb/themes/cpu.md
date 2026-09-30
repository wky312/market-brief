# CPU：Intel、AMD、Arm
> 最後更新：2026-09-30（W40：加入 CPU:GPU 比例結構性轉變）

## 目前觀點
- AI 推論與代理式應用讓伺服器 CPU 成為新的瓶頸：TrendForce 指出伺服器 CPU 供應受限，預期 2026 下半年到 2027 年逐步改善，並提到美系雲端商在 Q2 因此囤積 DRAM 庫存。
- **Intel**：Q2 營收 161 億美元（年增 25%），資料中心與 AI（DCAI）63 億美元（年增 59%）。Xeon 6+ 是首款以 Intel 18A 製造的伺服器產品。
- **AMD**：資料中心營收 67.2 億美元（年增 107%），占總營收 58%；Q3 指引約 130 億美元 ±3 億。
- **Arm**：權利金與授權雙成長；資料中心權利金年增逾一倍；自研 AGI CPU（2026 年 3 月推出）客戶需求已逾 20 億美元，涵蓋 FY27–FY28。
- **需求結構在變，不只是供應吃緊**：TrendForce 分析，AI 資料中心的 CPU:GPU 比例目前約 1:4 到 1:8，代理式 AI（agentic AI）的任務調度、工具呼叫、子任務間資料傳遞等「協調層」工作落在 CPU 上，預期比例將移向 1:1 到 1:2。Arm 估計傳統 AI 資料中心每 GW 約需 3000 萬顆 CPU 核心，代理式 AI 時代將達 1.2 億顆（四倍）。
- 對台灣供應鏈的意義：CPU 需求拉動 CPU 載板（見 [[themes/abf-substrate]]）與先進封裝；記憶體配置與 CPU 供應連動（見 [[themes/memory]]）。

## 關鍵數據
| 項目 | 數值 | 日期 | 來源 |
|---|---|---|---|
| Intel Q2 營收 | 161 億美元，年增 25%（去年同期 129 億） | 2026-Q2 | 【一手】[Intel 新聞稿](https://www.intc.com/news-events/press-releases/detail/1776/intel-reports-second-quarter-2026-financial-results) |
| Intel DCAI／CCPG | 63 億美元（+59%）／89 億美元（+13%） | 2026-Q2 | 【一手】同上 |
| Intel 毛利率（GAAP／non-GAAP） | 40.4%／41.8%；Q3 指引 41.0%／42.0% | 2026-Q2 | 【一手】同上 |
| Intel Q3 營收指引 | 158–168 億美元 | 2026-Q3 | 【一手】同上 |
| AMD Q2 營收 | 115.36 億美元，年增 50%、季增 13% | 2026-Q2 | 【一手】[AMD 新聞稿](https://ir.amd.com/news-events/press-releases/detail/1295/amd-reports-second-quarter-2026-financial-results) |
| AMD 資料中心 | 67.18 億美元，年增 107%，占營收 58% | 2026-Q2 | 【一手】同上 |
| AMD Client／Gaming | Client 30.62 億（+23%）；Gaming 7.79 億（−31%） | 2026-Q2 | 【一手】同上 |
| AMD Q3 指引 | 約 130 億美元 ±3 億（年增約 41%） | 2026-Q3 | 【一手】同上 |
| Arm FY27 Q1 營收 | 12.9 億美元，年增 22%（權利金 7.15 億，授權 5.74 億） | 2026 年 8 月 | 【一手】[Arm 新聞稿](https://newsroom.arm.com/news/arm-q1-fye27-results) |
| Arm AGI CPU 需求 | 逾 20 億美元（FY27–FY28） | 2026 年 8 月 | 【一手】同上 |
| Arm Neoverse 累計出貨 | 逾 15 億核心 | 2026 年 8 月 | 【一手】同上 |
| 伺服器 CPU 供應 | 受限；2H26–2027 逐步改善 | 2026-07-09 | 【一手，機構預估】[TrendForce](https://www.trendforce.com/presscenter/news/20260709-13140.html) |
| CPU:GPU 比例（目前 → 代理式 AI 時代） | 1:4~1:8 → 1:1~1:2 | 2026-04-14 | 【一手，機構分析】[TrendForce Insights](https://insights.trendforce.com/p/agentic-ai-cpu-gpu) |
| 每 GW CPU 核心需求（傳統 → 代理式 AI） | 3000 萬顆 → 1.2 億顆（4 倍） | 2026-04-14 | 【一手，引述 Arm】同上 |

## 證據日誌（新的在最上面）
- 2026-09-30｜彙整 TrendForce 對代理式 AI 如何推升 CPU 需求結構的分析（4 月發布，本週媒體大量引用）｜【一手，機構分析】[TrendForce Insights](https://insights.trendforce.com/p/agentic-ai-cpu-gpu)｜影響：強化
- 2026-09-24｜彙整 Intel、AMD、Arm 最新財報與 TrendForce 供應判斷｜見上表｜影響：強化
- 2026-08｜Arm FY27 Q1：資料中心權利金年增逾一倍，AGI CPU 需求逾 20 億美元｜【一手】[Arm](https://newsroom.arm.com/news/arm-q1-fye27-results)｜影響：強化
- 2026-08-04｜AMD Q2：資料中心營收翻倍｜【一手】[AMD](https://ir.amd.com/news-events/press-releases/detail/1295/amd-reports-second-quarter-2026-financial-results)（日期依搜尋結果的 CNBC 網址推得，新聞稿本身未顯示）｜影響：強化
- 2026-07｜Intel Q2：營收 161 億美元，DCAI +59%｜【一手】[Intel](https://www.intc.com/news-events/press-releases/detail/1776/intel-reports-second-quarter-2026-financial-results)｜影響：強化

## 待觀察事項
- 「Intel 暫時無法生產足夠 Xeon」「AMD EPYC Turin 交期 30 週以上」「伺服器 CPU 漲價 20%」等說法只見於搜尋摘要與聚合網站，【未查證】，需找財報電話會議逐字稿
- CPU 與 GPU 配比（Intel 稱代理式情境可能趨近 1:1）與 Arm 所說 2030 年 CPU 核心需求四倍，均為公司說法，未查證原文
- Intel 資本支出上修（超過 200 億美元）僅見於二手摘要，新聞稿未載明
