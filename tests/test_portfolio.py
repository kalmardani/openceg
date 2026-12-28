import tempfile,unittest,os
from pathlib import Path
from unittest.mock import patch
from openceg import portfolio
def report(name="Minta Kft.",tax="10537914",year=2025,revenue=1000,status="nincs_talalat"):
    return {"company":{"name":name,"tax_id":tax,"registration_number":"01-09-123456"},"checked_at":"2026-12-28T10:00:00+00:00","checks":{"nav":{"status":status,"as_of":"2026-09-30"}},"financials":[{"year":year,"net_revenue_huf":revenue,"profit_huf":10,"equity_huf":100,"source_url":"https://e-beszamolo.im.gov.hu/"}]}
class PortfolioTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{"OPENCEG_PORTFOLIO_DB":str(Path(self.tmp.name)/"db.sqlite3")});self.env.start()
    def tearDown(self):self.env.stop();self.tmp.cleanup()
    def test_save_read(self):
        r=report(); ident=portfolio.save(r)["id"]
        self.assertEqual(portfolio.load(ident)["report"],r)
        self.assertEqual(portfolio.list_snapshots()[0]["name"],"Minta Kft.")
    def test_snapshot_history(self):
        a=portfolio.load(portfolio.save(report(revenue=1000))["id"])
        b=portfolio.load(portfolio.save(report(revenue=2000,status="reszleges"))["id"])
        d=portfolio.compare_snapshots(a,b)
        self.assertEqual(d["comparison_type"],"history");self.assertEqual(d["financials"][0]["after"],2000);self.assertEqual(d["sources"][0]["changes"]["status"]["after"],"reszleges")
    def test_company_compare(self):
        a={"report":report()};b={"report":report(name="Másik Kft.",tax="24756107",revenue=3000)}
        d=portfolio.compare_snapshots(a,b)
        self.assertEqual(d["comparison_type"],"companies");self.assertEqual(d["common_years"],["2025"]);self.assertEqual(d["financials"][0]["second"],3000)
    def test_different_years(self):
        a={"report":report()};b={"report":report(name="Másik Kft.",tax="24756107",year=2024)}
        self.assertEqual(portfolio.compare_snapshots(a,b)["common_years"],[])
    def test_demo_rejected(self):
        with self.assertRaises(ValueError):portfolio.save({"demo":True})
    def test_bad_id(self):
        with self.assertRaises(ValueError):portfolio.load("not-id")
if __name__=="__main__":unittest.main()
