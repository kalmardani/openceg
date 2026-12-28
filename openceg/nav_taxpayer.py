"""Optional official NAV Online Invoice v3 queryTaxpayer adapter.

Reads a user's own technical user, only from environment or their OS keyring.
Never accesses invoices, submits data, saves secrets in project files or prints raw XML.
"""
from __future__ import annotations
import argparse, datetime as dt, getpass, hashlib, json, os, re, secrets
import urllib.error, urllib.request
import xml.etree.ElementTree as ET
from .network import https_handler

API="https://api.onlineszamla.nav.gov.hu/invoiceService/v3/queryTaxpayer"
DOCS="https://github.com/nav-gov-hu/Online-Invoice"
A="http://schemas.nav.gov.hu/OSA/3.0/api"
C="http://schemas.nav.gov.hu/NTCA/1.0/common"
B="http://schemas.nav.gov.hu/OSA/3.0/base"
SERVICE="OpenCeg NAV Online Szamla"
FIELDS={"login":"OPENCEG_NAV_LOGIN","password":"OPENCEG_NAV_PASSWORD","signing_key":"OPENCEG_NAV_SIGNING_KEY","own_tax":"OPENCEG_NAV_OWN_TAX"}
SCOPE="NAV Online Számla queryTaxpayer: belföldi adószám-ellenőrzés és szervezeti név/cím. Nem teljes cégjegyzék, nem tulajdonosi vagy beszámolóadat."
ET.register_namespace("",A);ET.register_namespace("common",C)
def secure_keyring():
    import keyring
    backend=keyring.get_keyring()
    module=type(backend).__module__
    if not any(module.startswith(prefix) for prefix in ("keyring.backends.macOS","keyring.backends.Windows","keyring.backends.SecretService","keyring.backends.kwallet","keyring.backends.libsecret")):
        raise ValueError("Nem felismert operációs rendszer-kulcstár. Használj munkamenet-környezeti változókat.")
    return keyring
def creds():
    c={k:os.environ.get(v,"") for k,v in FIELDS.items()}
    if all(c.values()):return c
    if any(c.values()):raise ValueError("A NAV környezeti változók hiányosak; mind a négy szükséges.")
    # Keyring access is explicitly enabled at launch, never silently requested.
    if os.environ.get("OPENCEG_NAV_KEYRING")!="1":return None
    try:
        keyring=secure_keyring()
        blob=keyring.get_password(SERVICE,"technical-user")
        if not blob:return None
        d=json.loads(blob)
        if not isinstance(d,dict) or not all(isinstance(d.get(k),str) and d[k] for k in FIELDS):raise ValueError()
        return {k:d[k] for k in FIELDS}
    except Exception:raise ValueError("A helyi kulcstárban nem olvasható a NAV technikai fiók.")
def validate_config(c):
    if not all(isinstance(c.get(k),str) and c[k] for k in FIELDS):raise ValueError("Hiányos NAV technikai fiók.")
    if not re.fullmatch(r"\d{8}",c["own_tax"]):raise ValueError("A saját adószám első nyolc számjegye szükséges.")
    if not 6<=len(c["login"])<=15 or any(ord(x)<32 for x in c["login"]):raise ValueError("A technikai felhasználónév formátuma hibás.")
def create_xml(tax,c,stamp=None,request_id=None):
    validate_config(c)
    root=tax[:8]
    if not re.fullmatch(r"\d{8}",root):raise ValueError("Hibás lekérdezett adószám.")
    stamp=stamp or dt.datetime.now(dt.timezone.utc)
    if stamp.tzinfo is None:raise ValueError("UTC időbélyeg szükséges.")
    stamp=stamp.astimezone(dt.timezone.utc)
    request_id=request_id or "OC"+secrets.token_hex(14).upper()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}",request_id):raise ValueError("Hibás kérésazonosító.")
    xml_stamp=stamp.strftime("%Y-%m-%dT%H:%M:%SZ")
    signature=hashlib.sha3_512((request_id+stamp.strftime("%Y%m%d%H%M%S")+c["signing_key"]).encode("utf-8")).hexdigest().upper()
    password_hash=hashlib.sha512(c["password"].encode("utf-8")).hexdigest().upper()
    req=ET.Element("{"+A+"}QueryTaxpayerRequest")
    def add(p,ns,k,v=None,attrs=None):
        e=ET.SubElement(p,"{"+ns+"}"+k,attrs or {})
        if v is not None:e.text=v
        return e
    h=add(req,C,"header")
    for k,v in [("requestId",request_id),("timestamp",xml_stamp),("requestVersion","3.0"),("headerVersion","1.0")]:add(h,C,k,v)
    u=add(req,C,"user")
    add(u,C,"login",c["login"]);add(u,C,"passwordHash",password_hash,{"cryptoType":"SHA-512"});add(u,C,"taxNumber",c["own_tax"]);add(u,C,"requestSignature",signature,{"cryptoType":"SHA3-512"})
    sw=add(req,A,"software")
    for k,v in [("softwareId","OPENCEG00000000001"),("softwareName","OpenCeg"),("softwareOperation","LOCAL_SOFTWARE"),("softwareMainVersion","0.3.0"),("softwareDevName","OpenCeg contributors"),("softwareDevContact","https://github.com/kalmardani/openceg"),("softwareDevCountryCode","HU")]:add(sw,A,k,v)
    add(req,A,"taxNumber",root)
    return ET.tostring(req,encoding="utf-8",xml_declaration=True)
def parse(raw,tax):
    if len(raw)>2*1024*1024 or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():raise ValueError("Váratlan XML válasz.")
    doc=ET.fromstring(raw)
    def child(p,ns,k):return p.find("{"+ns+"}"+k) if p is not None else None
    def val(p,ns,k):
        e=child(p,ns,k);return e.text.strip() if e is not None and e.text else ""
    if doc.tag!="{"+A+"}QueryTaxpayerResponse":raise ValueError("A NAV nem adott értelmezhető adózóválaszt.")
    res=child(doc,C,"result")
    if val(res,C,"funcCode")!="OK":raise ValueError("A NAV technikai vagy jogosultsági hibát jelzett.")
    valid=val(doc,A,"taxpayerValidity")
    if valid not in {"true","false","1","0"}:raise ValueError("A NAV az adószám érvényességét nem állapította meg.")
    ok=valid in {"true","1"}
    d={"status":"igazolt" if ok else "nincs_talalat","valid_domestic_tax":ok,"tax_root":tax[:8],"info_date":val(doc,A,"infoDate") or None,"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(),"source_url":DOCS,"scope":SCOPE}
    if not ok:return d
    taxpayer=child(doc,A,"taxpayerData");detail=child(taxpayer,A,"taxNumberDetail")
    root=val(detail,B,"taxpayerId")
    if root!=tax[:8]:raise ValueError("A NAV válasz azonosítója nem egyezik a kéréssel.")
    incorporation=val(taxpayer,A,"incorporation")
    d["incorporation"]=incorporation
    if incorporation!="ORGANIZATION":
        # Do not expose personal names/addresses from individual tax records.
        d["status"]="reszleges";d["reason"]="Nem szervezeti adóalany; személyes adatokat nem emelünk át."
        return d
    d["official_name"]=val(taxpayer,A,"taxpayerName");d["short_name"]=val(taxpayer,A,"taxpayerShortName")
    vat=val(detail,B,"vatCode");county=val(detail,B,"countyCode")
    if re.fullmatch(r"\d",vat) and re.fullmatch(r"\d{2}",county):d["full_tax_id"]=f"{root}-{vat}-{county}"
    addresses=child(taxpayer,A,"taxpayerAddressList")
    for item in addresses or []:
        if val(item,A,"taxpayerAddressType")!="HQ":continue
        address=child(item,A,"taxpayerAddress")
        d["registered_office"]=", ".join(x for x in (val(address,B,k) for k in ["countryCode","postalCode","city","streetName","publicPlaceCategory","number","building","staircase","floor","door"]) if x)
        break
    if not d["official_name"]:d["status"]="reszleges";d["reason"]="Érvényes adószám, de a szervezet neve nem szerepel a válaszban."
    return d

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise urllib.error.HTTPError(API,403,"Átirányítás tiltott",None,None)

def check(tax):
    c=creds()
    if c is None:return {"status":"nem_konfiguralt","source_url":DOCS,"scope":SCOPE,"reason":"Opcionális NAV technikai fiók nincs beállítva."}
    req=urllib.request.Request(API,data=create_xml(tax,c),headers={"Content-Type":"application/xml; charset=UTF-8","Accept":"application/xml","User-Agent":"OpenCeg/0.3"})
    try:
        with urllib.request.build_opener(NoRedirect,https_handler()).open(req,timeout=20) as response:
            return parse(response.read(2*1024*1024+1),tax)
    except Exception:
        # Never reflect upstream bodies, logs or credential contents.
        return {"status":"nem_ertekelheto","source_url":DOCS,"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(),"scope":SCOPE,"reason":"A NAV nem adott ellenőrizhető választ. Ellenőrizd a technikai fiók jogosultságát és a szolgáltatás elérhetőségét."}

def configure():
    try:keyring=secure_keyring()
    except (ImportError,ValueError):raise SystemExit("OS-kulcstárhoz telepítsd az opcionális keyring csomagot.")
    print("A NAV technikai fiók beállítása csak a saját géped kulcstárába kerül.")
    c={"own_tax":input("Saját adószám első 8 számjegye: ").strip(),"login":input("Technikai felhasználónév: ").strip(),"password":getpass.getpass("Technikai jelszó: "),"signing_key":getpass.getpass("XML aláírókulcs: ")}
    validate_config(c)
    keyring.set_password(SERVICE,"technical-user",json.dumps(c))
    print("Elmentve az OS-kulcstárba. Indítás: OPENCEG_NAV_KEYRING=1 python -m openceg.server")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("command",choices=["configure","check"]);p.add_argument("tax",nargs="?");a=p.parse_args()
    if a.command=="configure":configure()
    else:
        if not a.tax or not re.fullmatch(r"\d{8}(?:-\d-\d{2})?",a.tax):p.error("Adószám szükséges.")
        print(json.dumps(check(a.tax),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
