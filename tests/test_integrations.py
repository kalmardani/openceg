import csv,datetime as dt,hashlib,io,json,os,unittest,xml.etree.ElementTree as ET,zipfile,tempfile
from pathlib import Path
from unittest.mock import patch
from openpyxl import Workbook
from openceg import nav_taxpayer as nt,nav_employment as ne,cordis

class NavTaxpayerTest(unittest.TestCase):
    def setUp(self):self.c={"login":"TESTUSER123","password":"fiction-password","signing_key":"fiction-signing","own_tax":"10537914"}
    def test_request_signature(self):
        t=dt.datetime(2026,12,28,1,2,3,tzinfo=dt.timezone.utc)
        raw=nt.create_xml("10537914",self.c,t,"RID1")
        d=ET.fromstring(raw)
        self.assertEqual(d.findtext(".//{"+nt.C+"}requestSignature"),hashlib.sha3_512(b"RID120261228010203fiction-signing").hexdigest().upper())
        self.assertNotIn(b"fiction-password",raw);self.assertNotIn(b"fiction-signing",raw)
        self.assertEqual(d.findtext("{"+nt.A+"}taxNumber"),"10537914")
    def response(self,inc="ORGANIZATION",root="10537914",valid="true"):
        return f'''<QueryTaxpayerResponse xmlns="{nt.A}" xmlns:c="{nt.C}" xmlns:b="{nt.B}"><c:result><c:funcCode>OK</c:funcCode></c:result><infoDate>2026-12-28T00:00:00Z</infoDate><taxpayerValidity>{valid}</taxpayerValidity><taxpayerData><taxpayerName>Fiktív Kft.</taxpayerName><taxNumberDetail><b:taxpayerId>{root}</b:taxpayerId><b:vatCode>4</b:vatCode><b:countyCode>44</b:countyCode></taxNumberDetail><incorporation>{inc}</incorporation><taxpayerAddressList><taxpayerAddressItem><taxpayerAddressType>HQ</taxpayerAddressType><taxpayerAddress><b:postalCode>1000</b:postalCode><b:city>Minta</b:city></taxpayerAddress></taxpayerAddressItem></taxpayerAddressList></taxpayerData></QueryTaxpayerResponse>'''.encode()
    def test_response(self):
        d=nt.parse(self.response(),"10537914")
        self.assertEqual(d["full_tax_id"],"10537914-4-44")
        self.assertEqual(d["official_name"],"Fiktív Kft.")
        self.assertEqual(d["registered_office"],"1000, Minta")
    def test_no_personal_record(self):
        d=nt.parse(self.response("SELF_EMPLOYED"),"10537914")
        self.assertNotIn("official_name",d);self.assertNotIn("registered_office",d)
    def test_wrong_id(self):
        with self.assertRaises(ValueError):nt.parse(self.response(root="10537915"),"10537914")
    def test_inactive(self):
        self.assertEqual(nt.parse(self.response(valid="false"),"10537914")["status"],"nincs_talalat")
    def test_opt_in(self):
        with patch.dict(os.environ,{},clear=True):self.assertEqual(nt.check("10537914")["status"],"nem_konfiguralt")

class EmploymentTest(unittest.TestCase):
    def fake(self,invalid=False):
        w=Workbook();s=w.active;s.title="webre BNAF 2026.12.h.közzététel"
        s.append(["Sorszám","Adózó neve","Székhely (Lakcím)","Adószám \n(Adóazonosító jel)","Jogsértést megállapító határozat kelte","Véglegesség","Közzététel napja"])
        now=dt.date.today();s.append([1,"Fiktív Kft.","Minta","10537914-4-44",now,now,now]);s.append([2,"Személy","Cím","1053791412",now,now,now])
        if invalid:s.append([3,"X",None,"?",now,now,now])
        f=io.BytesIO();w.save(f);return f.getvalue()
    def test_matches_only_corporate(self):
        d=ne.inspect(self.fake(),"10537914","undeclared")
        self.assertEqual(len(d["matches"]),1);self.assertEqual(d["personal_id_rows_excluded"],1)
        self.assertNotIn("Személy",str(d))
    def test_unknown_never_negative(self):
        d=ne.inspect(self.fake(True),"99999999","undeclared")
        self.assertEqual(d["status"],"reszleges")

class CordisTest(unittest.TestCase):
    def test_snapshot(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            z.writestr("organization.csv","projectID;organisationID;vatNumber;name;shortName;country;role;activityType;ecContribution;netEcContribution;active\n1;2;HU10537914;Fiktív Minta Kft.;Minta;HU;participant;PRC;10;9;true\n1;3;DE99999;Unrelated;X;DE;participant;PRC;9;8;true\n")
            z.writestr("project.csv","id;title;acronym;startDate;endDate;ecMaxContribution\n1;Fiktív projekt;TEST;2025-01-01;2026-12-31;20\n")
        rows=cordis.records(buf.getvalue(),"horizon")
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]["tax_root"],"10537914");self.assertEqual(rows[0]["net_ec_contribution_eur"],"9")
    def test_missing_index(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"OPENCEG_CORDIS_DB":str(Path(tmp)/"none.sqlite")}):
            self.assertEqual(cordis.check("Fiktív Kft.","10537914")["status"],"nem_konfiguralt")
if __name__=="__main__":unittest.main()
