import unittest
from openceg.documents import account_pages, registry_text, import_pdf
from openceg.vies import parse

HEADER="""A cég elnevezése: Fiktív Minta Kft.                                                                    Pénznem: HUF
Nyilvántartási száma: 01-09-123456                                                                     Pénzegység: ezer
Adószáma: 10537914-4-44
2025. január 01. - 2025. december 31. időszakra vonatkozó
"""
def page(heading,*rows):
    return HEADER+heading+"\n"+"Sorszám  Tételsor elnevezése              Előző üzleti év adatai    Tárgyévi adatok\n"+"\n".join("    "+str(i).zfill(3)+".    "+n.ljust(40)+("12".rjust(13))+str(v).rjust(22) for i,(n,v) in enumerate(rows,1))
BAL=page("MÉRLEGE, Mikrogazdálkodó",("D. Saját tőke","30 000"),("VII. Adózott eredmény","-1 234"))
INC=page("EREDMÉNYKIMUTATÁSA, Összköltség eljárással",("I. Értékesítés nettó árbevétele","100 000"),("D. Adózott eredmény","-1 234"))
REG="""Tárolt Cégkivonat
2025. december 21. napján hatályos adatai a következők:
1.
Cégjegyzékszám:01-09-123456
2.
2/1. Fiktív Minta Korlátolt Felelősségű Társaság
3.
3/1. Fiktív Minta Kft.
5.
5/1. 1000 Minta, Példa utca 1.
11.
11/1.
Összesen 3 000 000 HUF
21.
21/1. Adószám: 10537914-4-44.
Adószám státusza: érvényes adószám
1/1. Fiktív Holding Kft.
A tagsági jogviszony kezdete: 2025/01/01
1/2. Minta Személy (an.: Példa)
Adóazonosító jel: 1234567890
A tagsági jogviszony kezdete: 2025/01/01
"""
class DocTest(unittest.TestCase):
    def test_accounts(self):
        d=account_pages([BAL,INC],"10537914-4-44","01-09-123456")
        self.assertEqual((d["net_revenue_huf"],d["profit_huf"],d["equity_huf"]),(100_000_000,-1_234_000,30_000_000))
    def test_multpage(self):
        d=account_pages([page("MÉRLEGE, Mikrogazdálkodó",("Eszközök (aktívák) összesen","80 000")),BAL,INC],"10537914","01-09-123456")
        self.assertEqual(d["assets_huf"],80_000_000)
    def test_bad_identity(self):
        with self.assertRaises(ValueError):account_pages([BAL,INC],"10537915","01-09-123456")
    def test_bad_period(self):
        with self.assertRaises(ValueError):account_pages([BAL.replace("január 01.","február 01."),INC],"10537914")
    def test_bad_currency(self):
        with self.assertRaises(ValueError):account_pages([BAL.replace("HUF","EUR"),INC],"10537914")
    def test_profit_mismatch(self):
        with self.assertRaises(ValueError):account_pages([BAL,INC.replace("-1 234","-2 234")],"10537914")
    def test_duplicate_statement(self):
        with self.assertRaises(ValueError):account_pages([BAL,INC,INC],"10537914")
    def test_missing_current(self):
        bad=INC.replace("100 000","       ").rstrip()
        with self.assertRaises(ValueError):account_pages([BAL,bad],"10537914")
    def test_registry_no_personal_identifiers(self):
        d=registry_text(REG,"10537914","01-09-123456")
        self.assertEqual(d["company"]["short_name"],"Fiktív Minta Kft.")
        self.assertEqual(d["registered_capital"]["amount"],3000000)
        self.assertEqual(d["corporate_member_candidates"],["Fiktív Holding Kft."])
        self.assertNotIn("1234567890",str(d))
        self.assertNotIn("Minta Személy",str(d))
    def test_registry_fail_wrong_reg(self):
        with self.assertRaises(ValueError):registry_text(REG,"10537914","99-09-123456")
    def test_reject_not_pdf(self):
        with self.assertRaises(ValueError):import_pdf(b"<html>error</html>","registry","10537914")
    def test_vies_scope(self):
        xml=b'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><v:checkVatResponse xmlns:v="urn:ec.europa.eu:taxud:vies:services:checkVat:types"><v:countryCode>HU</v:countryCode><v:vatNumber>10537914</v:vatNumber><v:requestDate>2026-12-28</v:requestDate><v:valid>false</v:valid></v:checkVatResponse></s:Body></s:Envelope>'
        self.assertFalse(parse(xml,"10537914")["valid_eu_vat"])
        with self.assertRaises(ValueError):parse(xml,"10537915")
if __name__=="__main__":unittest.main()
