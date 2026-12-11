import http.client
import importlib.util
import io
import json
import pathlib
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location(
    "fetch_prices", pathlib.Path(__file__).resolve().parent.parent / "scripts" / "fetch_prices.py"
)
fp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fp)


class BuildTest(unittest.TestCase):
    def test_roc_date(self):
        self.assertEqual(fp.roc("1151208"), "2026-12-08")
        self.assertEqual(fp.roc("991231"), "")

    def test_price(self):
        self.assertEqual(fp.price("1,050.5"), 1050.5)
        self.assertIsNone(fp.price("--"))
        self.assertIsNone(fp.price("0"))

    def test_parse_twse_daily(self):
        data = {
            "stat": "OK",
            "date": "20261209",
            "tables": [
                {"title": "價格指數", "fields": ["指數", "收盤指數"], "data": [["發行量加權", "1"]]},
                {
                    "fields": ["證券代號", "證券名稱", "成交股數", "收盤價"],
                    "data": [["00631L", "元大台灣50正2", "1", "24.15"], ["2330", "台積電", "1", "2,130.00"]],
                },
            ],
        }
        date, rows = fp.parse_twse_daily(data)
        self.assertEqual(date, "2026-12-09")
        self.assertEqual(rows[0], ("00631L", "元大台灣50正2", "24.15"))
        self.assertIsNone(fp.parse_twse_daily({"stat": "很抱歉，沒有符合條件的資料!"}))

    def test_build_filters_and_merges(self):
        twse = (
            "2026-12-09",
            [
                ("2330", "台積電", "2,130.00"),
                ("00631L", "元大台灣50正2", "24.15"),
                ("00679B", "元大美債20年", "26.35"),
                ("030001", "某權證", "1.00"),
                ("1101", "停牌", "--"),
            ],
        )
        tpex = fp.tpex_rows(
            [
                {"Date": "1151209", "SecuritiesCompanyCode": "6488", "CompanyName": "環球晶", "Close": "530.00"},
                {"Date": "1151209", "SecuritiesCompanyCode": "2330", "CompanyName": "重複", "Close": "1.00"},
            ]
        )
        out = fp.build(twse, tpex)
        self.assertEqual(out["twse"], "2026-12-09")
        self.assertEqual(out["tpex"], "2026-12-09")
        self.assertEqual(out["items"]["2330"], ["台積電", 2130.0])
        self.assertEqual(out["items"]["00631L"], ["元大台灣50正2", 24.15])
        self.assertIn("00679B", out["items"])
        self.assertIn("6488", out["items"])
        self.assertNotIn("030001", out["items"])
        self.assertNotIn("1101", out["items"])
        self.assertEqual(out["count"], 4)


if __name__ == "__main__":
    unittest.main()


class RobustFetchTest(unittest.TestCase):
    def test_get_retries_incomplete_read(self):
        calls = []

        def fake(req, timeout):
            calls.append(1)
            if len(calls) == 1:
                raise http.client.IncompleteRead(b"x", 10)
            return io.BytesIO(b'{"ok": 1}')

        with mock.patch.object(fp.urllib.request, "urlopen", fake), mock.patch.object(fp.time, "sleep"):
            self.assertEqual(fp.get("http://x", tries=3, wait=0), {"ok": 1})
        self.assertEqual(len(calls), 2)

    def test_tpex_failure_still_outputs_twse(self):
        rows = [(f"{1000 + i}", f"股{i}", "10") for i in range(600)] + [("0050", "元大台灣50", "86.15")]

        def boom(url, **k):
            raise OSError("down")

        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(fp, "twse_latest", lambda: ("2026-12-11", rows)), \
                mock.patch.object(fp, "get", boom):
            out = pathlib.Path(d) / "p.json"
            fp.main(["x", str(out)])
            data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(data["items"]["0050"][1], 86.15)
        self.assertEqual(data["tpex"], "")
