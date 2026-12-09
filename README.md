# 資產配置計算機

輸入現金金額、各檔台股的持有股數與目標比例，算出目前比例，以及要買賣多少才能再平衡。

## 線上版
https://leeyouyi.github.io/asset-allocation-calculator/

由 `.github/workflows/ci.yml` 部署：推送到 main 時，以及台北時間週一到週五 15:13 與 21:13，先跑完下方 CI 檢查，全部通過才抓最新收盤價並部署。

Vercel 版：由 Vercel 連結本 repo，推送到 main 時自動部署（`vercel.json`）。股價 `/prices.json` 轉向讀取 GitHub Pages 上每天更新的那一份，所以兩個網站的股價一致。

## 檔案
- `index.html`：計算機網頁（單一檔案，含畫面、計算與圖表）。持股資料存在瀏覽器 localStorage（鍵名 `alloc-v1`）。
- `prices.json`：台股收盤價（執行時產生，不放進版本控制）。網頁會讀同目錄下的這個檔案。
- `scripts/fetch_prices.py`：抓證交所每日收盤行情（當天更新）與櫃買中心收盤價，產生 `prices.json`。

## 更新股價
```
python3 scripts/fetch_prices.py prices.json
```

## 計算流程
股數 × 股價 → 市值 → 總資產（含本次投入資金）→ 目前比例 → 目標金額 = 總資產 × 目標 % → 差額 = 買入／賣出金額 → ÷ 股價 = 約幾股

## CI
每次推送或開 PR 時，GitHub Actions（`.github/workflows/ci.yml`）會跑以下檢查，在 main 上全部通過才會部署：
- `node scripts/check_html.mjs index.html`：檢查網頁內嵌 JavaScript 語法，以及程式用到的元素 id 都存在
- `ruff check scripts tests`：Python 程式風格與錯誤檢查
- `python -m unittest discover -s tests`：股價整理邏輯的單元測試（用固定測資，不連網）
