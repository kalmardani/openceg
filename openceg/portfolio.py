"""Immutable personal snapshots, local SQLite only; no cloud sync or telemetry."""
from __future__ import annotations
import datetime as dt,json,os,re,sqlite3,uuid
from pathlib import Path
from .core import validate_tax,validate_name
MAX_REPORT=5*1024*1024
def db_path():
    override=os.environ.get("OPENCEG_PORTFOLIO_DB")
    return Path(override) if override else Path.home()/".local"/"share"/"openceg"/"portfolio.sqlite3"
def connect():
    p=db_path();p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    db=sqlite3.connect(p,timeout=10)
    try:os.chmod(p,0o600)
    except OSError:pass
    db.execute("CREATE TABLE IF NOT EXISTS snapshots(id TEXT PRIMARY KEY,tax_root TEXT NOT NULL,name TEXT NOT NULL,captured TEXT NOT NULL,saved TEXT NOT NULL,report TEXT NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS snapshot_by_company ON snapshots(tax_root,saved)")
    db.commit();return db
def save(report):
    if not isinstance(report,dict) or report.get("demo"):raise ValueError("Fiktív minta nem menthető.")
    c=report.get("company",{})
    if not isinstance(c,dict):raise ValueError("Cégazonosító hiányzik.")
    tax=validate_tax(c.get("tax_id",""));name=validate_name(c.get("name",""))
    captured=report.get("checked_at")
    if not isinstance(captured,str):raise ValueError("Lekérdezési időbélyeg hiányzik.")
    stamp=dt.datetime.fromisoformat(captured)
    if stamp.tzinfo is None:raise ValueError("Időzóna hiányzik.")
    if not isinstance(report.get("checks"),dict) or not isinstance(report.get("financials",[]),list):raise ValueError("Érvénytelen jelentés.")
    blob=json.dumps(report,ensure_ascii=False,allow_nan=False)
    if len(blob.encode())>MAX_REPORT:raise ValueError("Túl nagy jelentés.")
    ident=str(uuid.uuid4());saved=dt.datetime.now(dt.timezone.utc).isoformat()
    db=connect()
    try:
        db.execute("INSERT INTO snapshots VALUES (?,?,?,?,?,?)",(ident,tax[:8],name,captured,saved,blob));db.commit()
    finally:db.close()
    return {"id":ident,"saved_at":saved}
def list_snapshots():
    db=connect()
    try:
        rows=db.execute("SELECT id,tax_root,name,captured,saved FROM snapshots ORDER BY saved DESC LIMIT 1000").fetchall()
        return [{"id":a,"tax_root":b,"name":c,"checked_at":d,"saved_at":e} for a,b,c,d,e in rows]
    finally:db.close()
def load(ident):
    try:uuid.UUID(ident)
    except (ValueError,TypeError):raise ValueError("Hibás jelentésazonosító.")
    db=connect()
    try:
        r=db.execute("SELECT report,saved FROM snapshots WHERE id=?",(ident,)).fetchone()
        if r is None:raise ValueError("A mentett jelentés nem található.")
        return {"report":json.loads(r[0]),"saved_at":r[1],"id":ident}
    finally:db.close()
def compare_snapshots(first,second):
    # No score. Only comparable observations and explicit source/date changes.
    a,b=first["report"],second["report"]
    if a.get("company",{}).get("tax_id","")[:8]!=b.get("company",{}).get("tax_id","")[:8]:
        ay={str(x["year"]):x for x in a.get("financials",[]) if isinstance(x,dict) and "year" in x}
        by={str(x["year"]):x for x in b.get("financials",[]) if isinstance(x,dict) and "year" in x}
        common=sorted(set(ay)&set(by),reverse=True)
        rows=[]
        for year in common:
            for field in ("net_revenue_huf","profit_huf","equity_huf","assets_huf","liabilities_huf"):
                x=ay[year].get(field);y=by[year].get(field)
                if x is not None or y is not None:rows.append({"year":year,"field":field,"first":x,"second":y,"first_source":ay[year].get("source_url"),"second_source":by[year].get("source_url")})
        return {"comparison_type":"companies","first":a["company"],"second":b["company"],"financials":rows,"common_years":common,"scope":"Csak a két mentett jelentésben egyező üzleti évek megadott forintadatai. A vállalati és konszolidált beszámolók, eltérő időszakok és eltérő számviteli feltételek nem hasonlíthatók össze automatikusan. Nem hitelképességi rangsor."}
    ra=a.get("company",{}).get("registration_number");rb=b.get("company",{}).get("registration_number")
    if ra and rb and ra!=rb:raise ValueError("Azonos adótörzsszám mellett eltérő cégjegyzékszám; kézi azonosítás szükséges.")
    changes=[]
    for k in sorted(set(a.get("checks",{}))|set(b.get("checks",{}))):
        x=a.get("checks",{}).get(k,{}) ; y=b.get("checks",{}).get(k,{})
        fields=("status","as_of","total_notices","total_matches","valid_eu_vat","valid_domestic_tax","official_name")
        delta={f:{"before":x.get(f),"after":y.get(f)} for f in fields if x.get(f)!=y.get(f)}
        if delta:changes.append({"source":k,"changes":delta})
    def by_year(r):return {str(x["year"]):x for x in r.get("financials",[]) if isinstance(x,dict) and "year" in x}
    ay,by=by_year(a),by_year(b)
    fin=[]
    for year in sorted(set(ay)|set(by)):
        x=ay.get(year,{});y=by.get(year,{})
        for key in ("net_revenue_huf","profit_huf","equity_huf","assets_huf","liabilities_huf"):
            if x.get(key)!=y.get(key):fin.append({"year":year,"field":key,"before":x.get(key),"after":y.get(key)})
    return {"comparison_type":"history","company":b["company"]["name"],"before":a["checked_at"],"after":b["checked_at"],"sources":changes,"financials":fin,
            "scope":"Mentett állapotok összevetése, nem önálló friss lekérdezés. Az eltérés jelenthet adatfrissítést, eltérő lefedettséget vagy javított beszámolót."}
