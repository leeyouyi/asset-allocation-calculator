#!/usr/bin/env python3
"""抓證交所與櫃買中心最新收盤價，輸出 prices.json（給資產配置計算機用）。
用法：python3 -I fetch_prices.py <輸出路徑>"""
import json, re, sys, urllib.request
TWSE = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
TPEX = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes"
CODE = re.compile(r"^(\d{4}|00\d{2,4}[A-Z]?)$")  # 一般股票與 ETF，排除權證等

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "alloc-calculator", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)

def roc(d):
    d = str(d).strip()
    return f"{int(d[:-4]) + 1911}-{d[-4:-2]}-{d[-2:]}" if len(d) >= 7 else ""

def price(v):
    try:
        x = float(str(v).replace(",", ""))
        return x if x > 0 else None
    except ValueError:
        return None

items, dates = {}, {}
for r in get(TWSE):
    c = str(r.get("Code", "")).strip(); p = price(r.get("ClosingPrice"))
    if CODE.match(c) and p:
        items[c] = [str(r.get("Name", "")).strip(), p]; dates["twse"] = roc(r.get("Date"))
for r in get(TPEX):
    c = str(r.get("SecuritiesCompanyCode", "")).strip(); p = price(r.get("Close"))
    if CODE.match(c) and p and c not in items:
        items[c] = [str(r.get("CompanyName", "")).strip(), p]; dates["tpex"] = roc(r.get("Date"))
if len(items) < 500:
    sys.exit(f"資料太少（{len(items)} 筆），不輸出")
out = {"twse": dates.get("twse", ""), "tpex": dates.get("tpex", ""), "count": len(items), "items": items}
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print(out["twse"], out["tpex"], out["count"])
