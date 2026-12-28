"""Local index for legitimately reusable company-level registry snapshots.

This is a normalized import format, NOT an undocumented government API.
No person-level rows, scraping, or sample records are shipped.
"""
from __future__ import annotations
import datetime as dt, hashlib, json, os, re, sqlite3, unicodedata
from pathlib import Path
from urllib.parse import urlparse

FIELDS=("registration_number","name","tax_id","status","legal_form","registered_office","registration_date","nace","status_date")
MAX_LINE=64*1024
LICENSES={"CC0-1.0","CC-BY-4.0"}
def path():
    p=os.environ.get("OPENCEG_REGISTRY_DB")
    return Path(p) if p else Path.home()/".local"/"share"/"openceg"/"registry.sqlite3"
def norm(s):
    return " ".join("".join(x for x in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(x)).split())
def date(s):
    if not isinstance(s,str):raise ValueError("Érvénytelen dátum.")
    return dt.date.fromisoformat(s).isoformat()
def metadata(m):
    if not isinstance(m,dict) or m.get("format")!="openceg-registry/1":raise ValueError("Nem OpenCég 1. számú cégadat-export.")
    if m.get("license") not in LICENSES:raise ValueError("Igazolt CC0 vagy CC BY 4.0 forrás szükséges.")
    u=urlparse(m.get("source_url",""))
    if u.scheme!="https" or not u.hostname or u.username or u.password:raise ValueError("HTTPS forráslink szükséges.")
    if not isinstance(m.get("source_name"),str) or not m["source_name"].strip():raise ValueError("Forrás megnevezése hiányzik.")
    if m.get("coverage") not in {"full","partial"}:raise ValueError("A lefedettséget meg kell adni.")
    if type(m.get("count")) is not int or m["count"]<=0:raise ValueError("A forrás rekordszáma kötelező.")
    m={k:m[k] for k in ("format","license","source_url","source_name","coverage","count","as_of")}
    m["as_of"]=date(m["as_of"])
    return m
def record(r):
    if not isinstance(r,dict) or set(r)-set(FIELDS):raise ValueError("Ismeretlen vagy személyes adatmező a rekordban.")
    if not all(isinstance(v,str) and len(v)<=1000 for v in r.values()):raise ValueError("Hibás mezőérték.")
    if not re.fullmatch(r"\d{2}-\d{2}-\d{6,7}",r.get("registration_number","")):raise ValueError("Hibás cégjegyzékszám.")
    if not r.get("name","").strip():raise ValueError("Hiányzó cégnév.")
    tax=r.get("tax_id","")
    if tax:
        if not re.fullmatch(r"\d{8}(?:-\d-\d{2})?",tax) or sum(int(n)*w for n,w in zip(tax[:8],[9,7,3,1,9,7,3,1]))%10:raise ValueError("Hibás adószám.")
    for f in ("registration_date","status_date"):
        if r.get(f):date(r[f])
    return r
def import_snapshot(stream,db_path=None):
    """Read full NDJSON snapshot, validate count and identifiers, then commit atomically."""
    target=Path(db_path or path());target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    def line():
        raw=stream.readline(MAX_LINE+1)
        if len(raw)>MAX_LINE:raise ValueError("Túl hosszú adatsor.")
        return raw
    first=line()
    if not first:raise ValueError("Üres adatállomány.")
    m=metadata(json.loads(first.decode("utf-8-sig")))
    h=hashlib.sha256(first)
    db=sqlite3.connect(target,timeout=20)
    try:
        try:os.chmod(target,0o600)
        except OSError:pass
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1),value TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS companies (reg TEXT PRIMARY KEY,tax TEXT,name TEXT NOT NULL,normalized TEXT NOT NULL,record TEXT NOT NULL)")
        old=db.execute("SELECT value FROM meta WHERE id=1").fetchone()
        if old:
            prev=json.loads(old[0])
            if prev["as_of"]>m["as_of"]:raise ValueError("A betöltött állomány régebbi a helyi indexnél.")
            if prev["coverage"]=="full" and m["coverage"]!="full":raise ValueError("Teljes állományt részleges nem írhat felül.")
        db.execute("DELETE FROM companies")
        count=0
        while True:
            raw=line()
            if not raw:break
            h.update(raw)
            if not raw.strip():continue
            r=record(json.loads(raw))
            try:db.execute("INSERT INTO companies VALUES(?,?,?,?,?)",(r["registration_number"],r.get("tax_id","")[:8],r["name"],norm(r["name"]),json.dumps(r,ensure_ascii=False)))
            except sqlite3.IntegrityError:raise ValueError("Ismétlődő cégjegyzékszám az állományban.")
            count+=1
            if count>m["count"]:raise ValueError("Rekordszám eltérés.")
        if count!=m["count"]:raise ValueError("Rekordszám eltérés; a korábbi adatbázis megmarad.")
        m.update(sha256=h.hexdigest(),imported_at=dt.datetime.now(dt.timezone.utc).isoformat())
        db.execute("INSERT OR REPLACE INTO meta VALUES(1,?)",(json.dumps(m,ensure_ascii=False),))
        db.execute("CREATE INDEX IF NOT EXISTS company_tax ON companies(tax)")
        db.execute("CREATE INDEX IF NOT EXISTS company_name ON companies(normalized)")
        db.commit()
        return m
    except BaseException:db.rollback();raise
    finally:db.close()
def search(query="",db_path=None):
    target=Path(db_path or path())
    if not target.is_file():return {"metadata":None,"entries":[]}
    db=sqlite3.connect(target)
    try:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meta'").fetchone():return {"metadata":None,"entries":[]}
        r=db.execute("SELECT value FROM meta WHERE id=1").fetchone()
        if not r:return {"metadata":None,"entries":[]}
        q=norm(str(query).strip())[:180]
        rows=db.execute("SELECT record FROM companies WHERE reg=? OR tax=? OR instr(normalized,?)>0 ORDER BY name LIMIT 50",(q,q[:8],q)).fetchall() if len(q)>=2 else []
        return {"metadata":json.loads(r[0]),"entries":[json.loads(x[0]) for x in rows]}
    finally:db.close()
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("action",choices=["import","search"]);p.add_argument("value");a=p.parse_args()
    if a.action=="import":
        with open(a.value,"rb") as f:print(json.dumps(import_snapshot(f),ensure_ascii=False,indent=2))
    else:print(json.dumps(search(a.value),ensure_ascii=False,indent=2))
