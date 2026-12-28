"""Local, opt-in CORDIS EU research funding index built from official open CSV distributions.
Only Hungarian organisation/project fields are retained, no whole data ZIP is distributed.
"""
from __future__ import annotations
import argparse,csv,datetime as dt,hashlib,io,json,os,re,sqlite3,tempfile,unicodedata,zipfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request
from .network import urlopen
CATALOG="https://data.europa.eu/api/hub/search/datasets/"
DATA={
 "horizon":("https://cordis.europa.eu/data/cordis-HORIZONprojects-csv.zip","cordis-eu-research-projects-under-horizon-europe-2021-2027"),
 "h2020":("https://cordis.europa.eu/data/cordis-h2020projects-csv.zip","cordish2020projects")}
DOCS="https://cordis.europa.eu/about/services/en"
SCOPE="CORDIS Horizon 2020 és Horizon Europe kutatási projektjei, magyar résztvevők. Az EU-hozzájárulás nem feltétlenül ténylegesen kifizetett összeg; a többi támogatási programról nem ad teljes képet."
MAX=120*1024*1024
def cache_path():return Path(os.environ.get("OPENCEG_CORDIS_DB",str(Path.home()/".cache"/"openceg"/"cordis.sqlite3")))
def norm(s):return " ".join(re.sub(r"[^\w\s]", " ",unicodedata.normalize("NFC",s or "").casefold()).split())
def root(s):
    s=re.sub(r"\s|-","",str(s or "")).upper()
    if re.fullmatch(r"HU\d{8}(?:\d{3})?",s):return s[2:10]
    return None
def get(url,max_size):
    host=urlparse(url).hostname
    if urlparse(url).scheme!="https" or host not in {"data.europa.eu","cordis.europa.eu"}:raise ValueError("Nem hivatalos CORDIS-forrás.")
    with urlopen(Request(url,headers={"User-Agent":"OpenCeg/0.3 (official public datasets)"}),timeout=90) as r:
        if urlparse(r.geturl()).hostname!=host:raise ValueError("Váratlan átirányítás.")
        data=r.read(max_size+1)
    if len(data)>max_size:raise ValueError("Túl nagy adatforrás.")
    return data
def metadata(program):
    u,key=DATA[program];doc=json.loads(get(CATALOG+key,4*1024*1024))["result"]
    matches=[d for d in doc["distributions"] if u in (d.get("download_url") or [])]
    if len(matches)!=1 or matches[0].get("license",{}).get("id") not in {"COM_REUSE","CC_BY_4_0"}:raise ValueError("A forrás újrahasznosítási licence nem azonosítható.")
    d=matches[0]
    return {"program":program,"source_url":u,"catalog_url":CATALOG+key,"license":d["license"].get("resource"),"as_of":str(d.get("modified") or doc.get("modified") or "")[:10]}
def records(raw,program):
    if not raw.startswith(b"PK") or len(raw)>MAX:raise ValueError("Érvénytelen CORDIS ZIP.")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if len(z.infolist())>100 or sum(i.file_size for i in z.infolist())>500*1024*1024:raise ValueError("Váratlan adatcsomagméret.")
        out=[]
        with z.open("organization.csv") as f:
            rows=csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline=""),delimiter=";")
            need={"projectID","organisationID","vatNumber","name","shortName","country","role","activityType","ecContribution","netEcContribution","active"}
            if not need<=set(rows.fieldnames or []):raise ValueError("CORDIS szervezeti séma megváltozott.")
            for r in rows:
                if r["country"]!="HU":continue
                if not re.fullmatch(r"\d+",r["projectID"]):raise ValueError("Hibás projektazonosító.")
                name=r["name"].strip()
                if not name:continue
                out.append({"program":program,"project_id":r["projectID"],"organisation_id":r["organisationID"],"tax_root":root(r["vatNumber"]),"official_name":name,"name_norm":norm(name),"short_norm":norm(r["shortName"]),"role":r["role"],"activity":r["activityType"],"ec_contribution_eur":r["ecContribution"] or None,"net_ec_contribution_eur":r["netEcContribution"] or None,"active":r["active"],"title":None,"acronym":None,"start_date":None,"end_date":None,"project_max_ec_contribution_eur":None})
        ids={r["project_id"] for r in out};projects={}
        with z.open("project.csv") as f:
            rows=csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline=""),delimiter=";")
            need={"id","title","acronym","startDate","endDate","ecMaxContribution"}
            if not need<=set(rows.fieldnames or []):raise ValueError("CORDIS projektséma megváltozott.")
            for p in rows:
                if p["id"] in ids:projects[p["id"]]=p
        if not out or not ids<=set(projects):raise ValueError("Hiányos magyar CORDIS adatcsomag.")
        for r in out:
            p=projects[r["project_id"]]
            r.update(title=p["title"],acronym=p["acronym"],start_date=p["startDate"],end_date=p["endDate"],project_max_ec_contribution_eur=p["ecMaxContribution"] or None)
        return out
def refresh(local_files=None):
    p=cache_path();p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".cordis-",suffix=".sqlite3",dir=p.parent);os.close(fd)
    try:
        db=sqlite3.connect(tmp)
        try:
            db.execute("CREATE TABLE meta (program TEXT PRIMARY KEY, info TEXT)")
            db.execute("CREATE TABLE participation (program TEXT, project_id TEXT, organisation_id TEXT,tax_root TEXT, name_norm TEXT,short_norm TEXT,record TEXT)")
            db.execute("CREATE INDEX by_tax ON participation(tax_root)")
            db.execute("CREATE INDEX by_name ON participation(name_norm,short_norm)")
            for program in DATA:
                info=metadata(program)
                raw=Path(local_files[program]).read_bytes() if local_files else get(info["source_url"],MAX)
                rows=records(raw,program)
                info.update(sha256=hashlib.sha256(raw).hexdigest(),rows=len(rows),downloaded_at=dt.datetime.now(dt.timezone.utc).isoformat(),provenance="local_supplied_archive" if local_files else "official_download")
                db.execute("INSERT INTO meta VALUES (?,?)",(program,json.dumps(info)))
                db.executemany("INSERT INTO participation VALUES (?,?,?,?,?,?,?)",[(r["program"],r["project_id"],r["organisation_id"],r["tax_root"],r["name_norm"],r["short_norm"],json.dumps(r,ensure_ascii=False)) for r in rows])
                print(program,len(rows),"Hungarian participation rows",info["as_of"])
            db.commit()
        finally:db.close()
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def check(name,tax):
    path=cache_path()
    if not path.is_file():return {"status":"nem_konfiguralt","scope":SCOPE,"source_url":DOCS,"reason":"A helyi CORDIS index még nincs letöltve. Használd a felületen az EU-adatok frissítése gombot."}
    db=sqlite3.connect(str(path.resolve().as_uri())+"?mode=ro",uri=True)
    try:
        meta=[json.loads(r[0]) for r in db.execute("SELECT info FROM meta")]
        if {m["program"] for m in meta}!=set(DATA):raise ValueError("A CORDIS index nem teljes a két programra.")
        rows=db.execute("SELECT record FROM participation WHERE tax_root=? OR (name_norm=? OR short_norm=?)",(tax[:8],norm(name),norm(name))).fetchall()
        matches=[]
        for (raw,) in rows:
            r=json.loads(raw)
            r["match_type"]="VAT-egyezés" if r["tax_root"]==tax[:8] else "Névjelölt (ellenőrizendő)"
            r.pop("name_norm",None);r.pop("short_norm",None)
            r["source_url"]="https://cordis.europa.eu/project/id/"+r["project_id"]
            matches.append(r)
        matches.sort(key=lambda x:(x["match_type"]!="VAT-egyezés",x["program"],x["project_id"]))
        stale=any(not re.fullmatch(r"20\d{2}-\d{2}-\d{2}",str(m.get("as_of"))) or (dt.date.today()-dt.date.fromisoformat(m["as_of"])).days>90 for m in meta)
        return {"status":"reszleges" if stale else "talalat_jelolt" if matches else "nincs_talalat","reason":"Az egyik helyi adatállomány 90 napnál régebbi; frissítsd a helyi indexet a felületen." if stale else None,"matches":matches[:50],"total_matches":len(matches),"truncated":len(matches)>50,"datasets":meta,"source_url":DOCS,"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(),"scope":SCOPE+" Forrás: CORDIS, © Európai Unió, újrahasznosítva a 2011/833/EU bizottsági határozat szerint."}
    finally:db.close()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("command",choices=["refresh"]);p.add_argument("--horizon-file");p.add_argument("--h2020-file");a=p.parse_args()
    if bool(a.horizon_file)!=bool(a.h2020_file):p.error("Két helyi fájl szükséges, vagy egyik sem.")
    refresh({"horizon":a.horizon_file,"h2020":a.h2020_file} if a.horizon_file else None)
if __name__=="__main__":main()
