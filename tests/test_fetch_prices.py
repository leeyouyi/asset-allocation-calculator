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

    def test_build_filters_and_merges(self):
        twse = [
            {"Date": "1151208", "Code": "2330", "Name": "台積電", "ClosingPrice": "2130.00"},
            {"Date": "1151208", "Code": "0050", "Name": "元大台灣50", "ClosingPrice": "91.30"},
            {"Date": "1151208", "Code": "00679B", "Name": "元大美債20年", "ClosingPrice": "26.35"},
            {"Date": "1151208", "Code": "030001", "Name": "某權證", "ClosingPrice": "1.00"},
            {"Date": "1151208", "Code": "1101", "Name": "停牌", "ClosingPrice": ""},
        ]
        tpex = [
            {"Date": "1151209", "SecuritiesCompanyCode": "6488", "CompanyName": "環球晶", "Close": "530.00"},
            {"Date": "1151209", "SecuritiesCompanyCode": "2330", "CompanyName": "重複", "Close": "1.00"},
        ]
        out = fp.build(twse, tpex)
        self.assertEqual(out["twse"], "2026-12-08")
        self.assertEqual(out["tpex"], "2026-12-09")
        self.assertEqual(out["items"]["2330"], ["台積電", 2130.0])
        self.assertIn("00679B", out["items"])
        self.assertIn("6488", out["items"])
        self.assertNotIn("030001", out["items"])
        self.assertNotIn("1101", out["items"])
        self.assertEqual(out["count"], 4)


if __name__ == "__main__":
    unittest.main()
