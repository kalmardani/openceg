"""Official EU VIES SOAP web service; no credentials.
This checks intra-EU VAT registration, not domestic company or VAT status.
"""
import datetime as dt, re, xml.etree.ElementTree as ET
from urllib.request import Request
from .network import urlopen
from urllib.parse import urlparse
URL="https://ec.europa.eu/taxation_customs/vies/services/checkVatService"
WSDL="https://ec.europa.eu/taxation_customs/vies/checkVatService.wsdl"
NS="urn:ec.europa.eu:taxud:vies:services:checkVat:types"
SOAP="http://schemas.xmlsoap.org/soap/envelope/"
def parse(raw,root):
    if len(raw)>1024*1024 or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():raise ValueError("Váratlan XML válasz.")
    doc=ET.fromstring(raw)
    if doc.find(".//{"+SOAP+"}Fault") is not None:raise ValueError("A VIES nem tudta ellenőrizni a közösségi adószámot.")
    result=doc.find(".//{"+NS+"}checkVatResponse")
    if result is None:raise ValueError("Nincs értelmezhető VIES válasz.")
    def value(key):
        x=result.find("{"+NS+"}"+key)
        return x.text.strip() if x is not None and x.text else ""
    if value("countryCode")!="HU" or value("vatNumber")!=root or value("valid") not in {"true","false"} or not re.match(r"^20\d{2}-\d{2}-\d{2}",value("requestDate")):
        raise ValueError("A VIES válasza nem egyezik a kéréssel.")
    valid=value("valid")=="true"
    return {"status":"igazolt" if valid else "nincs_talalat","valid_eu_vat":valid,"vat_number":"HU"+root,"request_date":value("requestDate"),"source_url":WSDL,"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(),
            "scope":"Kizárólag a közösségi áfa-nyilvántartás ellenőrzése. Negatív találat nem jelenti a magyar adószám érvénytelenségét vagy a cég megszűnését."}
def check(tax):
    root=tax[:8]
    if not re.fullmatch(r"\d{8}",root):raise ValueError("Hibás törzsszám.")
    env=ET.Element("{"+SOAP+"}Envelope");body=ET.SubElement(env,"{"+SOAP+"}Body");q=ET.SubElement(body,"{"+NS+"}checkVat")
    ET.SubElement(q,"{"+NS+"}countryCode").text="HU";ET.SubElement(q,"{"+NS+"}vatNumber").text=root
    req=Request(URL,data=ET.tostring(env,encoding="utf-8",xml_declaration=True),headers={"Content-Type":"text/xml; charset=utf-8","SOAPAction":'""',"User-Agent":"OpenCeg/0.2"})
    with urlopen(req,timeout=20) as r:
        if urlparse(r.geturl()).hostname!="ec.europa.eu":raise ValueError("Váratlan átirányítás.")
        return parse(r.read(1024*1024+1),root)
