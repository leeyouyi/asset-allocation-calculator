#!/usr/bin/env python3
"""抓證交所與櫃買中心最新收盤價，輸出 prices.json（給資產配置計算機用）。
用法：python3 -I fetch_prices.py <輸出路徑>

上市：先用證交所「每日收盤行情」（收盤後當天就更新），抓不到才退回 OpenAPI（隔天才更新）。
上櫃：櫃買中心 OpenAPI（當天更新）。"""
import datetime
import json
import re
import sys
import time
import urllib.request

TWSE_DAILY = "https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date={d}&type=ALLBUT0999&response=json"
TWSE_OPENAPI = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
TPEX = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes"
CODE = re.compile(r"^(\d{4}|00\d{2,4}[A-Z]?)$")  # 一般股票與 ETF，排除權證等
MIN_ITEMS = 500
TAIPEI = datetime.timezone(datetime.timedelta(hours=8))


def get(url, tries=3, wait=10):
    """抓 JSON；連線中斷、下載不完整（IncompleteRead）或逾時就等一下重試。"""
    req = urllib.request.Request(url, headers={"User-Agent": "alloc-calculator", "Accept": "application/json"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception as e:  # 網路問題都重試，最後一次才丟出
            if i == tries - 1:
                raise
            print(f"{url} 第 {i + 1} 次失敗：{e}，{wait * (i + 1)} 秒後重試", file=sys.stderr)
            time.sleep(wait * (i + 1))


def roc(d):
    """民國日期 1151208 → 2026-12-08。"""
    d = str(d).strip()
    return f"{int(d[:-4]) + 1911}-{d[-4:-2]}-{d[-2:]}" if len(d) >= 7 else ""


def price(v):
    try:
        x = float(str(v).replace(",", ""))
        return x if x > 0 else None
    except ValueError:
        return None


def parse_twse_daily(data):
    """證交所每日收盤行情 → (日期, [(代號, 名稱, 收盤價)])；當天沒資料回傳 None。"""
    if not isinstance(data, dict) or data.get("stat") != "OK":
        return None
    for t in data.get("tables") or []:
        fields = t.get("fields") or []
        if "證券代號" in fields and "收盤價" in fields:
            ic, iname, ip = fields.index("證券代號"), fields.index("證券名稱"), fields.index("收盤價")
            rows = [(str(r[ic]).strip(), str(r[iname]).strip(), r[ip]) for r in t.get("data") or []]
            if rows:
                d = str(data.get("date", ""))
                return (f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else "", rows)
    return None


def twse_latest(today=None, days=7):
    today = today or datetime.datetime.now(TAIPEI).date()
    for i in range(days):
        d = today - datetime.timedelta(days=i)
        try:
            got = parse_twse_daily(get(TWSE_DAILY.format(d=d.strftime("%Y%m%d"))))
        except Exception as e:  # noqa: BLE001 - 換下一天或退回 OpenAPI
            print(f"每日收盤行情 {d} 失敗：{e}", file=sys.stderr)
            continue
        if got:
            return got
    rows = get(TWSE_OPENAPI)
    date = roc(rows[0].get("Date")) if rows else ""
    return date, [(str(r.get("Code", "")).strip(), str(r.get("Name", "")).strip(), r.get("ClosingPrice")) for r in rows]


def tpex_rows(data):
    date = roc(data[0].get("Date")) if data else ""
    return date, [
        (str(r.get("SecuritiesCompanyCode", "")).strip(), str(r.get("CompanyName", "")).strip(), r.get("Close"))
        for r in data
    ]


def build(twse, tpex):
    """twse、tpex 皆為 (日期, [(代號, 名稱, 收盤價)])。上市優先。"""
    items = {}
    for _, rows in (twse, tpex):
        for c, name, p in rows:
            p = price(p)
            if CODE.match(c) and p and c not in items:
                items[c] = [name, p]
    return {"twse": twse[0], "tpex": tpex[0], "count": len(items), "items": items}


def main(argv):
    if len(argv) != 2:
        sys.exit("用法：python3 -I fetch_prices.py <輸出路徑>")
    # 上市、上櫃各自抓，一邊失敗仍輸出另一邊，不讓整份股價檔消失
    try:
        twse = twse_latest()
    except Exception as e:  # noqa: BLE001
        print(f"上市股價抓取失敗：{e}", file=sys.stderr)
        twse = ("", [])
    try:
        tpex = tpex_rows(get(TPEX))
    except Exception as e:  # noqa: BLE001
        print(f"上櫃股價抓取失敗：{e}", file=sys.stderr)
        tpex = ("", [])
    out = build(twse, tpex)
    if out["count"] < MIN_ITEMS:
        sys.exit(f"資料太少（{out['count']} 筆），不輸出")
    with open(argv[1], "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(out["twse"], out["tpex"], out["count"])


if __name__ == "__main__":
    main(sys.argv)
