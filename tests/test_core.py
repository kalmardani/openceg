import datetime as dt, unittest
from unittest.mock import patch
from openceg import core,nav,nav_debt,ted

class CoreTest(unittest.TestCase):
    def test_valid_tax(self):self.assertEqual(core.validate_tax("10537914-4-44"),"10537914-4-44")
    def test_wrong_checksum(self):
        with self.assertRaises(ValueError):core.validate_tax("10537915")
    def test_malformed_tax(self):
        with self.assertRaises(ValueError):core.validate_tax("10537914 OR 1")
    def test_ted_empty(self):
        self.assertEqual(ted.summarize({"timedOut":False,"notices":[],"totalNoticeCount":0},"10537914","winner",25)["status"],"nincs_talalat")
    def test_ted_timeout(self):
        with self.assertRaises(ValueError):ted.summarize({"timedOut":True,"notices":[],"totalNoticeCount":0},"10537914","winner",25)
    def test_ted_candidate_not_win(self):
        d=ted.summarize({"timedOut":False,"totalNoticeCount":2,"notices":[{"publication-number":"42-2026","winner-identifier":["HU10537914"],"winner-name":["Other entity"]}]},"10537914","winner",1)
        self.assertEqual(d["status"],"talalat_jelolt");self.assertTrue(d["truncated"]);self.assertTrue(d["notices"][0]["tax_id_matches_notice"])
    def test_nav_html_not_xls(self):
        with self.assertRaises(ValueError):nav.inspect(b"<html>error</html>","10537914")
    def test_nav_debt_layout(self):
        q=nav.expected_quarter(dt.date.today());m=next(k for k,v in nav_debt.MONTHS.items() if v==q.month)
        title=f"180 NAPON 100 MILLIÓ NEM MAGÁNSZEMÉLY {q.year}. {m} {q.day}-I ÁLLAPOT ADÓSZÁM\n"
        d=nav_debt.parse_pages([title+"1  Minta Kft.    10537914\n2  Másik Kft.    22222222"],"10537914")
        self.assertEqual(d["status"],"talalat");self.assertEqual(d["matches"][0]["row"],1)
        self.assertEqual(nav_debt.parse_pages([title+"1 Minta Kft.    11111111"],"10537914")["status"],"nincs_talalat")
        with self.assertRaises(ValueError):nav_debt.parse_pages([title+"1 Minta Kft.    11111111\n3 Kft.    22222222"],"10537914")
    def test_no_false_identity(self):
        with patch.object(core,"gleif_search",return_value={"entries":[{"name":"X Kft.","registration_number":"01-09-123456"}],"scope":""}):
            self.assertEqual(core.gleif_check("X Kft.")["status"],"reszleges")
    def test_all_sources_failed(self):
        with patch.object(core,"nav_check",side_effect=TimeoutError("timeout")),patch.object(core.nav_debt,"check",side_effect=ValueError("PDF error")),patch.object(core,"ted_check",side_effect=ValueError("bad query")),patch.object(core,"gleif_check",side_effect=TimeoutError("timeout")),patch.object(core.vies,"check",side_effect=TimeoutError("timeout")),patch.object(core.nav_taxpayer,"check",side_effect=TimeoutError("timeout")),patch.object(core.nav_employment,"check",side_effect=TimeoutError("timeout")),patch.object(core.cordis,"check",side_effect=TimeoutError("timeout")):
            d=core.check_company("Minta Kft.","10537914")
            self.assertEqual(len(d["checks"]),9);self.assertTrue(all(x["status"]=="nem_ertekelheto" for x in d["checks"].values()))
    def test_external_url_denied(self):
        with self.assertRaises(ValueError):core.json_request("http://localhost:80/")
        with self.assertRaises(ValueError):nav.download("https://example.com")
if __name__=="__main__":unittest.main()
