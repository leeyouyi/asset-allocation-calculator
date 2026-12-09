import importlib.util
import pathlib
import unittest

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
