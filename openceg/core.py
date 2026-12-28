"""Public-source company research, no scraping of access-controlled registers."""
from __future__ import annotations
import concurrent.futures, datetime as dt, hashlib, json, re, unicodedata
from urllib.parse import urlencode, urlparse
from urllib.request import Request
from .network import urlopen
from . import nav, ted, nav_debt, vies, nav_taxpayer, nav_employment, cordis

GLEIF = "https://api.gleif.org/api/v1/lei-records"
MAX_JSON = 8 * 1024 * 1024
MANUAL = [
 ("registry", "Cégjegyzék, cégállapot és tulajdonosok", "https://cegportal.im.gov.hu/frontend/ceginformacio/ceg"),
 ("accounts", "Éves beszámolók és mérleg", "https://e-beszamolo.im.gov.hu/oldal/kezdolap/"),
 ("vat", "Belföldi áfaalanyiság", "https://nav.gov.hu/adatbazisok/adatbleker/afaalanyok/afaalanyok_egyszeru"),
 ("enforcement", "NAV végrehajtás", "https://nav.gov.hu/adatbazisok/adoslista/vegrehajtas_alattiak"),
 ("koma", "Köztartozásmentes adatbázis", "https://nav.gov.hu/adatbazisok/koztartozasmentes/egyszeru_lekerdezes"),
 ("ekr", "Hazai közbeszerzések (EKR)", "https://ekr.gov.hu/portal/kozbeszerzes/hirdetmenyek"),
 ("contracts", "Publikus szerződéstár", "https://ekr.gov.hu/ekr-szerzodestar/hu/"),
 ("cegkozlony", "Cégközlöny", "https://www.e-cegkozlony.gov.hu/"),
 ("court_records", "Bírósági nyilvános cégiratok – DÁP / Ügyfélkapu+", "https://eakta.birosag.hu/Cegbetekintes/"),
 ("sanctions", "Szankciósan törölt adószámok", "https://nav.gov.hu/adatbazisok/felfuggeszt/felfuggeszttorolt/felfuggeszttorolt_egyszeru"),
 ("kif", "Közpénzügyi közzétételek", "https://kif.gov.hu/adatszolgaltatasok/adat"),
 ("gvh", "Versenyhatósági döntések", "https://gvh.hu/dontesek/versenyhivatali_dontesek"),
 ("fts", "EU közvetlen és közvetett támogatások (FTS)", "https://ec.europa.eu/budget/financial-transparency-system/"),
 ("reliable", "NAV megbízható adózók", "https://nav.gov.hu/adatbazisok/megbizhato_adozok"),
 ("vat_returns", "Áfabevallást be nem nyújtók", "https://nav.gov.hu/adatbazisok/adatbleker/Afa_bevallast_be_nem_nyujto"),
]
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def normalize_name(s):
    return " ".join(re.sub(r"[^\w\s]", " ", unicodedata.normalize("NFC", str(s)).casefold()).split())
def validate_tax(s):
    s = str(s).strip()
    if not re.fullmatch(r"\d{8}(?:-\d-\d{2})?", s): raise ValueError("Nyolcjegyű törzsszámot vagy teljes magyar adószámot adj meg.")
    root=s[:8]
    if sum(int(n)*w for n,w in zip(root,[9,7,3,1,9,7,3,1]))%10: raise ValueError("Érvénytelen adószám-ellenőrzőszám.")
    return s
def validate_name(s):
    s=str(s).strip()
    if not 2<=len(s)<=180 or any(ord(c)<32 for c in s): raise ValueError("Adj meg 2–180 karakteres cégnevet.")
    return s
def json_request(url, payload=None):
    host=urlparse(url).hostname
    if urlparse(url).scheme!="https" or host not in {"api.gleif.org","api.ted.europa.eu"}:
        raise ValueError("Nem engedélyezett adatforrás.")
    req=Request(url, data=None if payload is None else json.dumps(payload).encode(),
                headers={"Accept":"application/json","Content-Type":"application/json","User-Agent":"OpenCeg/0.1 (public company records lookup)"})
    with urlopen(req,timeout=25) as res:
        if urlparse(res.geturl()).hostname!=host: raise ValueError("Váratlan átirányítás.")
        raw=res.read(MAX_JSON+1)
    if len(raw)>MAX_JSON: raise ValueError("Túl nagy válasz.")
    return json.loads(raw)
def lei_entry(item):
    a=item["attributes"]; e=a["entity"]; r=a["registration"]
    return {"lei":item["id"],"name":e["legalName"]["name"],"registration_number":e.get("registeredAs"),
            "jurisdiction":e.get("jurisdiction"),"entity_status":e.get("status"),"lei_status":r.get("status"),
            "updated":r.get("lastUpdateDate"),"creation_date":e.get("creationDate"),
            "source_url":GLEIF+"/"+item["id"]}
def gleif_search(name, reg=""):
    name=validate_name(name)
    filters={"filter[entity.legalAddress.country]":"HU","page[size]":20}
    filters["filter[entity.registeredAs]" if reg else "filter[entity.legalName]"]=reg or name
    url=GLEIF+"?"+urlencode(filters)
    raw=json_request(url)
    if not isinstance(raw.get("data"),list): raise ValueError("Váratlan GLEIF-válasz.")
    entries=[lei_entry(x) for x in raw["data"]]
    return {"source_url":url,"checked_at":now(),"entries":entries,
            "total":raw.get("meta",{}).get("pagination",{}).get("total"),
            "scope":"Csak LEI-azonosítóval rendelkező szervezetek. A névegyezés nem bizonyítja a keresett jogi személy azonosságát."}
def gleif_check(name, reg=""):
    result=gleif_search(name,reg)
    entries=result["entries"]
    matched=[x for x in entries if normalize_name(x["name"])==normalize_name(name) and reg and x["registration_number"]==reg]
    result["status"]="reszleges" if entries else "nincs_talalat"
    result["confirmed_by_name_and_registration_number"]=len(matched)==1
    if len(matched)==1:
        entity=matched[0]; code=entity["lei"]
        if not re.fullmatch(r"[A-Z0-9]{20}",code): raise ValueError("Hibás LEI.")
        detail=json_request(GLEIF+"/"+code)["data"]
        relations=[]
        for role in ("direct-parent","ultimate-parent"):
            links=detail.get("relationships",{}).get(role,{}).get("links",{})
            # Use only the GLEIF-documented relation URLs from the exact record.
            link=links.get("related") or links.get("reporting-exception")
            if not link: continue
            try:
                if not str(link).startswith(GLEIF+"/"+code+"/"): raise ValueError("Idegen kapcsolat URL.")
                item=json_request(link).get("data")
                if not item: continue
                if isinstance(item,dict) and "entity" in item.get("attributes",{}):
                    parent=lei_entry(item); relations.append({"role":role,"entity":parent,"source_url":link})
                elif isinstance(item,dict):
                    attrs=item.get("attributes",{})
                    relations.append({"role":role,"exception":attrs.get("reason") or attrs.get("exceptionReason") or "Jelentési kivétel; lásd a forrást.","source_url":link})
            except Exception:
                relations.append({"role":role,"status":"nem_ertekelheto","source_url":link})
        result["selected"]=entity; result["relationships"]=relations
        result["status"]="igazolt"
    result["scope"]+=" A LEI anyavállalati adatok számviteli konszolidációt mutatnak, nem teljes tulajdonosi hálót; a LEI-állapot nem hazai cégállapot."
    return result
def nav_check(tax):
    parser=nav.Links(); parser.feed(nav.download(nav.PAGE).decode("utf-8",errors="replace"))
    links=list(dict.fromkeys(parser.links))
    if len(links)!=1: raise ValueError("Az aktuális NAV-adatfájl nem azonosítható.")
    raw=nav.download(links[0]); result=nav.inspect(raw,tax[:8])
    if dt.date.fromisoformat(result["as_of"]) < nav.expected_quarter(dt.date.today()):
        result["status"]="reszleges"; result["reason"]="Elavult negyedéves lista."
    return {**result,"source_url":links[0],"source_page":nav.PAGE,"checked_at":now(),
            "sha256":hashlib.sha256(raw).hexdigest(),
            "scope":"Nagy összegű adóhiány adott negyedévi listája; nem NAV-tartozásmentességi igazolás."}
def ted_check(name,tax,since):
    q=ted.query_body(name,tax,since,"winner")
    raw=json_request(ted.API,{"query":q,"fields":ted.FIELDS,"page":1,"limit":25,"paginationMode":"PAGE_NUMBER"})
    return {**ted.summarize(raw,tax[:8],"winner",25),"source_url":ted.API,"checked_at":now(),"query":q,"since":since}
def check_company(name,tax,reg="",since=None):
    name=validate_name(name); tax=validate_tax(tax); reg=str(reg).strip()
    if reg and not re.fullmatch(r"\d{2}-\d{2}-\d{6,7}",reg): raise ValueError("Hibás cégjegyzékszám.")
    since=since or f"{dt.date.today().year-3}-01-01"
    dt.date.fromisoformat(since)
    jobs={"cordis":(cordis.check,(name,tax,),cordis.DOCS),"nav_employment":(nav_employment.check,(tax,"undeclared"),nav_employment.PAGE),"nav_labour":(nav_employment.check,(tax,"unsettled"),nav_employment.PAGE),"nav_taxpayer":(nav_taxpayer.check,(tax,),nav_taxpayer.DOCS),"vies":(vies.check,(tax,),vies.WSDL),"nav":(nav_check,(tax,),nav.PAGE),"nav_debt":(nav_debt.check,(tax,),nav_debt.PAGE),"ted":(ted_check,(name,tax,since),ted.DOCS),
          "gleif":(gleif_check,(name,reg),"https://www.gleif.org/en/lei-data/gleif-api")}
    def run(spec):
        fn, args, source=spec
        try: return fn(*args)
        except Exception as e: return {"status":"nem_ertekelheto","source_url":source,"checked_at":now(),"reason":str(e)[:300]}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        checks=dict(zip(jobs,pool.map(run,jobs.values())))
    return {"schema_version":1,"company":{"name":name,"tax_id":tax,"registration_number":reg,"identity_status":"user_supplied"},
            "checked_at":now(),"checks":checks,
            "manual_checks":[{"id":i,"label":l,"source_url":u,"status":"nem_ertekelheto"} for i,l,u in MANUAL],
            "disclaimer":"Nem hiteles cégkivonat, nem pénzügyi minősítés. Egy üres vagy sikertelen lekérdezés nem igazol kockázatmentességet."}
